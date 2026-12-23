package com.parhamsoltani.androidcilab.calculator

import org.junit.Assert.assertEquals
import org.junit.Test

class DigitGroupingTest {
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
