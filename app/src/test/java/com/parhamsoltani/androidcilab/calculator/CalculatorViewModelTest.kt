package com.parhamsoltani.androidcilab.calculator

import androidx.lifecycle.SavedStateHandle
import com.parhamsoltani.androidcilab.history.HistoryDao
import com.parhamsoltani.androidcilab.history.HistoryEntry
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

private class FakeHistoryDao : HistoryDao {
    private val entries = MutableStateFlow(emptyList<HistoryEntry>())
    private var nextId = 1L

    override fun observeAll(): Flow<List<HistoryEntry>> = entries
    override suspend fun insert(entry: HistoryEntry) =
        entries.update { listOf(entry.copy(id = nextId++)) + it }
    override suspend fun delete(id: Long) =
        entries.update { list -> list.filterNot { it.id == id } }
    override suspend fun deleteAll() = entries.update { emptyList() }
}

@OptIn(ExperimentalCoroutinesApi::class)
class CalculatorViewModelTest {
    private val savedState = SavedStateHandle()
    private lateinit var viewModel: CalculatorViewModel

    private val state get() = viewModel.state.value
    private val savedCalculations get() = state.history.map { it.expression to it.result }

    @Before
    fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
        viewModel = CalculatorViewModel(FakeHistoryDao(), savedState)
    }

    @After
    fun tearDown() = Dispatchers.resetMain()

    /** Presses each key in turn: `<` is backspace and `C` is clear. */
    private fun press(keys: String) = keys.forEach { key ->
        viewModel.onIntent(
            when (key) {
                '=' -> CalculatorIntent.Evaluate
                'C' -> CalculatorIntent.Clear
                '<' -> CalculatorIntent.Press(InputKey.Backspace)
                '.' -> CalculatorIntent.Press(InputKey.DecimalPoint)
                in '0'..'9' -> CalculatorIntent.Press(InputKey.Digit(key))
                else -> CalculatorIntent.Press(InputKey.Operator(key))
            }
        )
    }

    @Test
    fun resultBecomesInput() {
        press("2+3×4=")
        assertEquals("14", state.input)
        assertTrue(state.isResult)
        assertEquals("2+3×4", state.sourceExpression)
    }

    @Test
    fun digitOrDecimalPointAfterResultStartsNewExpression() {
        press("7+8=7")
        assertEquals("7", state.input)
        assertFalse(state.isResult)
        assertNull(state.sourceExpression)

        press("C7+8=.")
        assertEquals("0.", state.input)
    }

    @Test
    fun operatorAfterResultContinues() {
        press("7+8=+")
        assertEquals("15+", state.input)
        press("1=")
        assertEquals("16", state.input)
    }

    @Test
    fun backspaceAfterResultEditsIt() {
        press("7+8=<")
        assertEquals("1", state.input)
        press("2")
        assertEquals("12", state.input)
    }

    @Test
    fun errorKeepsExpressionUntilNextKey() {
        press("8÷0=")
        assertEquals(CalculatorError.DIVISION_BY_ZERO, state.error)
        assertEquals("8÷0", state.input)

        press("=")
        assertEquals(CalculatorError.DIVISION_BY_ZERO, state.error)

        press("<")
        assertNull(state.error)
        press("2")
        assertEquals("8÷2", state.input)
    }

    @Test
    fun incompleteAndTooLargeErrorsKeepExpression() {
        press("5+=")
        assertEquals(CalculatorError.INCOMPLETE, state.error)
        assertEquals("5+", state.input)

        press("C1000000000000000×1000000000000000=")
        assertEquals(CalculatorError.TOO_LARGE, state.error)
        assertEquals("1000000000000000×1000000000000000", state.input)
    }

    @Test
    fun clearRemovesInputAndErrorButNotHistory() {
        press("1+1=C")
        assertEquals("", state.input)
        press("8÷0=C")
        assertEquals("", state.input)
        assertNull(state.error)
        assertEquals(1, state.history.size)
    }

    @Test
    fun equalsOnEmptyInputDoesNothing() {
        press("=")
        assertEquals(CalculatorState(), state)
    }

    @Test
    fun inputIsRestoredFromSavedState() {
        press("12+3")
        viewModel = CalculatorViewModel(FakeHistoryDao(), savedState)
        assertEquals("12+3", state.input)
        assertFalse(state.isResult)
    }

    @Test
    fun resultIsRestoredAsResult() {
        press("12+3=")
        viewModel = CalculatorViewModel(FakeHistoryDao(), savedState)
        assertEquals("12+3", state.sourceExpression)
        press("7")
        assertEquals("7", state.input)
    }

    @Test
    fun savesSuccessfulCalculationsNewestFirst() {
        press("2+3×4=C2+2=C2+2=")
        assertEquals(listOf("2+2" to "4", "2+2" to "4", "2+3×4" to "14"), savedCalculations)
    }

    @Test
    fun doesNotSaveFailuresOrPlainNumbers() {
        press("8÷0=C5+=C−5=")
        assertEquals("−5", state.input)
        assertTrue(state.history.isEmpty())
    }

    @Test
    fun equalsOnResultDoesNotSaveAgain() {
        press("2+2==")
        assertEquals("4", state.input)
        assertEquals("2+2", state.sourceExpression)
        assertEquals(1, state.history.size)
    }

    @Test
    fun openAndCloseHistory() {
        viewModel.onIntent(CalculatorIntent.OpenHistory)
        assertTrue(state.isHistoryOpen)
        viewModel.onIntent(CalculatorIntent.CloseHistory)
        assertFalse(state.isHistoryOpen)
    }

    @Test
    fun reuseReplacesInputAndClosesHistory() {
        press("2+3×4=C8÷0=")
        viewModel.onIntent(CalculatorIntent.OpenHistory)
        viewModel.onIntent(CalculatorIntent.ReuseEntry(state.history.single()))
        assertEquals("2+3×4", state.input)
        assertNull(state.error)
        assertFalse(state.isHistoryOpen)

        press("5")
        assertEquals("2+3×45", state.input)
    }

    @Test
    fun deleteRemovesOnlyThatEntry() {
        press("1+1=C2+2=C5+")
        viewModel.onIntent(CalculatorIntent.DeleteEntry(state.history.last().id))
        assertEquals(listOf("2+2" to "4"), savedCalculations)
        assertEquals("5+", state.input)
    }

    @Test
    fun clearHistoryRemovesAllEntries() {
        press("1+1=C2+2=")
        viewModel.onIntent(CalculatorIntent.ClearHistory)
        assertTrue(state.history.isEmpty())
    }
}
