package com.parhamsoltani.androidcilab.calculator

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CalculatorEngineTest {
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

    /** Applies each character of [keys] in turn, with `<` as backspace. */
    private fun press(input: String, keys: String): String = keys.fold(input) { current, key ->
        applyKey(
            current,
            when (key) {
                '<' -> InputKey.Backspace
                '.' -> InputKey.DecimalPoint
                in '0'..'9' -> InputKey.Digit(key)
                else -> InputKey.Operator(key)
            },
        )
    }

    @Test
    fun buildsExpression() {
        assertEquals("2+3×4", press("", "2+3×4"))
    }

    @Test
    fun trailingOperatorIsReplaced() {
        assertEquals("5×", press("5+", "×"))
        assertEquals("5−", press("5+", "−"))
        assertEquals("5−", press("5−", "−"))
        assertEquals("5+", press("5−", "+"))
        assertEquals("5+", press("5×−", "+"))
        assertEquals("5÷", press("5×−", "÷"))
    }

    @Test
    fun minusStartsNegativeNumber() {
        assertEquals("−", press("", "−"))
        assertEquals("−", press("−", "−"))
        assertEquals("5×−3", press("5×", "−3"))
        assertEquals("5÷−", press("5÷", "−"))
        assertEquals("5×−", press("5×−", "−"))
    }

    @Test
    fun operatorsNeedPrecedingNumber() {
        for (operator in listOf("+", "×", "÷")) {
            assertEquals("", press("", operator))
            assertEquals("−", press("−", operator))
        }
    }

    @Test
    fun decimalPoint() {
        assertEquals("1.5", press("1.5", "."))
        assertEquals("1.", press("1.", "."))
        assertEquals("5+0.", press("5+", "."))
        assertEquals("0.", press("", "."))
        assertEquals("−0.", press("−", "."))
        assertEquals("1.5+2.", press("1.5+2", "."))
        assertEquals("5+", press("5.", "+"))
    }

    @Test
    fun leadingZeroIsReplaced() {
        assertEquals("5+7", press("5+0", "7"))
        assertEquals("0", press("0", "0"))
        assertEquals("−7", press("−0", "7"))
        assertEquals("100", press("10", "0"))
        assertEquals("0.07", press("0.0", "7"))
    }

    @Test
    fun backspaceRemovesLastCharacter() {
        assertEquals("12+", press("12+3", "<"))
        assertEquals("", press("", "<"))
    }

    @Test
    fun groupsIntegerPartOfEachNumber() {
        val cases = mapOf(
            "" to "",
            "123" to "123",
            "1234" to "1,234",
            "123456" to "123,456",
            "1234567" to "1,234,567",
            "1234.56789" to "1,234.56789",
            "1234." to "1,234.",
            "0.1234" to "0.1234",
            "−123456" to "−123,456",
            "1234567+1000" to "1,234,567+1,000",
            "5000×−1234.5678÷" to "5,000×−1,234.5678÷",
        )
        for ((input, expected) in cases) assertEquals(expected, groupDigits(input))
    }
}
