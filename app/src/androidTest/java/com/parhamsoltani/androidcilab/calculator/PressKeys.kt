package com.parhamsoltani.androidcilab.calculator

import androidx.compose.ui.test.junit4.ComposeTestRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.performClick

private val KEY_LABELS = mapOf(
    'C' to "Clear",
    '<' to "Backspace",
    '=' to "Equals",
    '.' to "Decimal point",
    PLUS to "Plus",
    MINUS to "Minus",
    TIMES to "Multiply",
    DIVIDE to "Divide",
)

/** Taps each key in turn: `<` is backspace and `C` is clear. */
fun ComposeTestRule.pressKeys(keys: String) = keys.forEach { key ->
    onNodeWithContentDescription(KEY_LABELS[key] ?: key.toString()).performClick()
}
