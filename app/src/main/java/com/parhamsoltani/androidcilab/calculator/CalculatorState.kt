package com.parhamsoltani.androidcilab.calculator

import com.parhamsoltani.androidcilab.history.HistoryEntry

data class CalculatorState(
    /** The current expression, or the last result if [isResult] is true. Has no grouping commas. */
    val input: String = "",
    val isResult: Boolean = false,
    /** The expression that produced the result, while the result is shown. */
    val sourceExpression: String? = null,
    val error: CalculatorError? = null,
    val history: List<HistoryEntry> = emptyList(),
    val isHistoryOpen: Boolean = false,
)

sealed interface CalculatorIntent {
    data class Press(val key: InputKey) : CalculatorIntent
    data object Clear : CalculatorIntent
    data object Evaluate : CalculatorIntent
    data object OpenHistory : CalculatorIntent
    data object CloseHistory : CalculatorIntent
    data class ReuseEntry(val entry: HistoryEntry) : CalculatorIntent
    data class DeleteEntry(val id: Long) : CalculatorIntent
    data object ClearHistory : CalculatorIntent
}
