package com.parhamsoltani.androidcilab.calculator

import java.math.BigDecimal
import java.math.MathContext
import java.math.RoundingMode

const val PLUS = '+'
const val MINUS = '−'
const val TIMES = '×'
const val DIVIDE = '÷'

fun Char.isOperator() = this == PLUS || this == MINUS || this == TIMES || this == DIVIDE

enum class CalculatorError { INCOMPLETE, INVALID, DIVISION_BY_ZERO, TOO_LARGE }

sealed interface CalculationResult {
    /** [value] is formatted so that it can be used as input again. */
    data class Success(val value: String) : CalculationResult
    data class Failure(val error: CalculatorError) : CalculationResult
}

/** Evaluates an expression written with `+ − × ÷` and no grouping commas. */
fun calculate(expression: String): CalculationResult {
    if (expression.isEmpty() || expression.last().isOperator()) {
        return CalculationResult.Failure(CalculatorError.INCOMPLETE)
    }
    return try {
        val value = Parser(expression).parse()
        if (value.abs() >= RESULT_LIMIT) {
            CalculationResult.Failure(CalculatorError.TOO_LARGE)
        } else {
            CalculationResult.Success(format(value))
        }
    } catch (e: CalculationException) {
        CalculationResult.Failure(e.error)
    }
}

/** Whether the expression has an operator other than a leading negative sign. */
fun hasOperation(expression: String): Boolean = expression.drop(1).any { it.isOperator() }

private val MATH_CONTEXT = MathContext(34, RoundingMode.HALF_UP)
private val RESULT_LIMIT = BigDecimal.TEN.pow(30)
private const val SIGNIFICANT_DIGITS = 15
private const val MAX_DECIMAL_PLACES = 30

private class CalculationException(val error: CalculatorError) : Exception()

/**
 * expression = term (("+" | "−") term)*
 * term       = factor (("×" | "÷") factor)*
 * factor     = "−"? number
 */
private class Parser(private val text: String) {
    private var position = 0

    fun parse(): BigDecimal {
        val value = expression()
        if (position != text.length) fail(CalculatorError.INVALID)
        return value
    }

    private fun expression(): BigDecimal {
        var value = term()
        while (true) {
            value = when {
                take(PLUS) -> value.add(term(), MATH_CONTEXT)
                take(MINUS) -> value.subtract(term(), MATH_CONTEXT)
                else -> return value
            }
        }
    }

    private fun term(): BigDecimal {
        var value = factor()
        while (true) {
            value = when {
                take(TIMES) -> value.multiply(factor(), MATH_CONTEXT)
                take(DIVIDE) -> {
                    val divisor = factor()
                    if (divisor.signum() == 0) fail(CalculatorError.DIVISION_BY_ZERO)
                    value.divide(divisor, MATH_CONTEXT)
                }
                else -> return value
            }
        }
    }

    private fun factor(): BigDecimal = if (take(MINUS)) number().negate() else number()

    private fun number(): BigDecimal {
        val start = position
        while (position < text.length && (text[position] in '0'..'9' || text[position] == '.')) {
            position++
        }
        // Rejects an empty number and more than one decimal point.
        return text.substring(start, position).toBigDecimalOrNull()
            ?: fail(CalculatorError.INVALID)
    }

    private fun take(symbol: Char): Boolean {
        if (position >= text.length || text[position] != symbol) return false
        position++
        return true
    }

    private fun fail(error: CalculatorError): Nothing = throw CalculationException(error)
}

private fun format(value: BigDecimal): String {
    // Negative for numbers such as 0.001, so their leading zeros aren't counted as significant.
    val integerDigits = value.precision() - value.scale()
    val decimalPlaces = (maxOf(SIGNIFICANT_DIGITS, integerDigits) - integerDigits)
        .coerceAtMost(MAX_DECIMAL_PLACES)
    val rounded =
        if (value.scale() > decimalPlaces) value.setScale(decimalPlaces, RoundingMode.HALF_UP) else value
    if (rounded.signum() == 0) return "0"
    return rounded.stripTrailingZeros().toPlainString().replace('-', MINUS)
}
