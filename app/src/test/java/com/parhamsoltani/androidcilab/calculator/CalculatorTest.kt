package com.parhamsoltani.androidcilab.calculator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CalculatorTest {
    private fun assertResult(expected: String, expression: String) =
        assertEquals(expression, CalculationResult.Success(expected), calculate(expression))

    private fun assertError(expected: CalculatorError, expression: String) =
        assertEquals(expression, CalculationResult.Failure(expected), calculate(expression))

    @Test
    fun multiplicationAndDivisionComeFirst() {
        assertResult("14", "2+3×4")
        assertResult("8", "10−4÷2")
    }

    @Test
    fun equalPrecedenceIsLeftToRight() {
        assertResult("45", "20÷2×5−3−2")
    }

    @Test
    fun negativeNumbers() {
        assertResult("−2", "−5+3")
        assertResult("−15", "5×−3")
        assertResult("−5", "−5")
        assertResult("0", "−0")
    }

    @Test
    fun decimalsAreAccurate() {
        assertResult("0.3", "0.1+0.2")
        assertResult("1", "1÷3×3")
        assertResult("5", "5.")
    }

    @Test
    fun divisionByZero() {
        assertError(CalculatorError.DIVISION_BY_ZERO, "8÷0")
        assertError(CalculatorError.DIVISION_BY_ZERO, "8÷−0.0")
        assertError(CalculatorError.DIVISION_BY_ZERO, "0÷0")
    }

    @Test
    fun incompleteExpressions() {
        assertError(CalculatorError.INCOMPLETE, "5+")
        assertError(CalculatorError.INCOMPLETE, "5×−")
        assertError(CalculatorError.INCOMPLETE, "−")
        assertError(CalculatorError.INCOMPLETE, "8÷0+")
    }

    @Test
    fun invalidExpressions() {
        assertError(CalculatorError.INVALID, "1.2.3")
        assertError(CalculatorError.INVALID, ".")
        assertError(CalculatorError.INVALID, "2+×3")
        assertError(CalculatorError.INVALID, "2a")
        assertError(CalculatorError.INVALID, "1,000")
        assertError(CalculatorError.INVALID, "1E5")
    }

    @Test
    fun resultsAreRoundedTo15SignificantDigits() {
        assertResult("0.666666666666667", "2÷3")
        assertResult("66.6666666666667", "200÷3")
        assertResult("−0.666666666666667", "−2÷3")
        assertResult("0.000666666666666667", "0.002÷3")
    }

    @Test
    fun trailingZerosAreRemoved() {
        assertResult("3", "1.50+1.50")
        assertResult("100", "100")
        assertResult("0", "1.5−1.5")
    }

    @Test
    fun integerDigitsAreNeverRoundedAway() {
        assertResult("999999998000000001", "999999999×999999999")
        assertResult("12345678901234567891", "12345678901234567890.5")
        assertResult("999999999999999999999999999999", "999999999999999999999999999999")
    }

    @Test
    fun resultsFromTheLimitAreTooLarge() {
        val limit = "1" + "0".repeat(30)
        assertError(CalculatorError.TOO_LARGE, "1000000000000000×1000000000000000")
        assertError(CalculatorError.TOO_LARGE, "−$limit")
        assertResult("1", "$limit÷$limit")
    }

    @Test
    fun verySmallResultsAreLimitedTo30DecimalPlaces() {
        assertResult("0." + "0".repeat(29) + "1", "0.000000000000001×0.000000000000001")
        assertResult("0", "0.000000000000001×0.0000000000000001")
    }

    @Test
    fun hasOperationIgnoresLeadingSign() {
        assertFalse(hasOperation(""))
        assertFalse(hasOperation("5"))
        assertFalse(hasOperation("−5"))
        assertTrue(hasOperation("−5+3"))
        assertTrue(hasOperation("5−3"))
    }
}
