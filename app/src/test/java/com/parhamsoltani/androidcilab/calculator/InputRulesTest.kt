package com.parhamsoltani.androidcilab.calculator

import org.junit.Assert.assertEquals
import org.junit.Test

class InputRulesTest {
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
}
