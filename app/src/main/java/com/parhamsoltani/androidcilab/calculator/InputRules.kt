package com.parhamsoltani.androidcilab.calculator

/** Keys that edit the end of the expression. */
sealed interface InputKey {
    data class Digit(val digit: Char) : InputKey
    data object DecimalPoint : InputKey
    data class Operator(val symbol: Char) : InputKey
    data object Backspace : InputKey
}

/** Returns the expression after pressing [key], or the same expression if the key is ignored. */
fun applyKey(input: String, key: InputKey): String = when (key) {
    is InputKey.Digit -> {
        val base = if (currentNumber(input) == "0") input.dropLast(1) else input
        base + key.digit
    }
    InputKey.DecimalPoint -> {
        val number = currentNumber(input)
        when {
            number.isEmpty() -> input + "0."
            '.' in number -> input
            else -> "$input."
        }
    }
    is InputKey.Operator -> applyOperator(input, key.symbol)
    InputKey.Backspace -> input.dropLast(1)
}

private fun currentNumber(input: String) = input.takeLastWhile { it in '0'..'9' || it == '.' }

private fun applyOperator(input: String, symbol: Char): String {
    val operand = input.removeSuffix(".").dropLastWhile { it.isOperator() }
    val trailingOperators = input.takeLastWhile { it.isOperator() }
    return when {
        operand.isEmpty() -> if (symbol == MINUS) MINUS.toString() else input
        // A minus after × or ÷ starts a negative number instead of replacing the operator.
        symbol == MINUS && (trailingOperators.startsWith(TIMES) || trailingOperators.startsWith(DIVIDE)) ->
            operand + trailingOperators.first() + MINUS
        else -> operand + symbol
    }
}
