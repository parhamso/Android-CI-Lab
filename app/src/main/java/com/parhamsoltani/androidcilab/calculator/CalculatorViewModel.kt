package com.parhamsoltani.androidcilab.calculator

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.parhamsoltani.androidcilab.history.HistoryRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class CalculatorState(
    /** The current expression, or the last result if [isResult] is true. Has no grouping commas. */
    val input: String = "",
    val isResult: Boolean = false,
    /** The expression that produced the result, while the result is shown. */
    val sourceExpression: String? = null,
    val error: CalculatorError? = null,
    val isHistoryOpen: Boolean = false,
)

sealed interface CalculatorIntent {
    data class Press(val key: InputKey) : CalculatorIntent
    data object Clear : CalculatorIntent
    data object Evaluate : CalculatorIntent
    data object OpenHistory : CalculatorIntent
    data object CloseHistory : CalculatorIntent
    data class ReuseExpression(val expression: String) : CalculatorIntent
}

class CalculatorViewModel(
    private val historyRepository: HistoryRepository,
    private val savedState: SavedStateHandle,
) : ViewModel() {
    private val _state = MutableStateFlow(
        CalculatorState(
            input = savedState[KEY_INPUT] ?: "",
            isResult = savedState[KEY_IS_RESULT] ?: false,
            sourceExpression = savedState[KEY_SOURCE],
        )
    )
    val state: StateFlow<CalculatorState> = _state.asStateFlow()

    fun onIntent(intent: CalculatorIntent) {
        when (intent) {
            is CalculatorIntent.Press -> press(intent.key)
            CalculatorIntent.Clear -> setInput("")
            CalculatorIntent.Evaluate -> evaluate()
            CalculatorIntent.OpenHistory -> _state.update { it.copy(isHistoryOpen = true) }
            CalculatorIntent.CloseHistory -> _state.update { it.copy(isHistoryOpen = false) }
            is CalculatorIntent.ReuseExpression -> setInput(intent.expression, closeHistory = true)
        }
    }

    private fun press(key: InputKey) {
        val current = state.value
        val startsNewExpression =
            current.isResult && (key is InputKey.Digit || key == InputKey.DecimalPoint)
        setInput(applyKey(if (startsNewExpression) "" else current.input, key))
    }

    private fun evaluate() {
        val current = state.value
        if (current.input.isEmpty() || current.isResult) return
        when (val result = calculate(current.input)) {
            is CalculationResult.Failure -> _state.update { it.copy(error = result.error) }
            is CalculationResult.Success -> {
                setInput(result.value, sourceExpression = current.input)
                if (hasOperation(current.input)) {
                    viewModelScope.launch {
                        historyRepository.save(current.input, result.value)
                    }
                }
            }
        }
    }

    /** Replaces the input and clears any error. The input is a result if it has a [sourceExpression]. */
    private fun setInput(
        input: String,
        sourceExpression: String? = null,
        closeHistory: Boolean = false,
    ) {
        val isResult = sourceExpression != null
        savedState[KEY_INPUT] = input
        savedState[KEY_IS_RESULT] = isResult
        savedState[KEY_SOURCE] = sourceExpression
        _state.update {
            it.copy(
                input = input,
                isResult = isResult,
                sourceExpression = sourceExpression,
                error = null,
                isHistoryOpen = it.isHistoryOpen && !closeHistory,
            )
        }
    }

    private companion object {
        const val KEY_INPUT = "input"
        const val KEY_IS_RESULT = "isResult"
        const val KEY_SOURCE = "sourceExpression"
    }
}
