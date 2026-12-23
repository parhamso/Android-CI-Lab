package com.parhamsoltani.androidcilab.calculator

import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.swipeLeft
import androidx.lifecycle.SavedStateHandle
import androidx.room.Room
import androidx.test.platform.app.InstrumentationRegistry
import com.parhamsoltani.androidcilab.history.HistoryDatabase
import com.parhamsoltani.androidcilab.ui.theme.AndroidCILabTheme
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test

class CalculatorScreenTest {
    @get:Rule
    val compose = createComposeRule()

    private lateinit var database: HistoryDatabase

    @Before
    fun setUp() {
        database = Room.inMemoryDatabaseBuilder(
            InstrumentationRegistry.getInstrumentation().targetContext,
            HistoryDatabase::class.java,
        ).build()
        val viewModel = CalculatorViewModel(database.historyDao(), SavedStateHandle())
        compose.setContent { AndroidCILabTheme { CalculatorScreen(viewModel) } }
    }

    @After
    fun tearDown() = database.close()

    private fun press(keys: String) = compose.pressKeys(keys)

    private fun assertDisplay(text: String) {
        compose.onNodeWithTag(DISPLAY_TAG).assertTextEquals(text)
    }

    /** Opens the history and waits until [count] entries have been loaded from the database. */
    private fun openHistory(count: Int) {
        click("History")
        compose.waitUntil(5_000) { deleteButtonCount() == count }
    }

    private fun deleteButtonCount() = compose
        .onAllNodes(hasContentDescription("Delete ", substring = true))
        .fetchSemanticsNodes().size

    private fun click(description: String) =
        compose.onNodeWithContentDescription(description).performClick()

    private fun waitForText(text: String) = compose.waitUntil(5_000) {
        compose.onAllNodes(hasText(text)).fetchSemanticsNodes().isNotEmpty()
    }

    @Test
    fun calculatesWithPrecedence() {
        press("2+3×4")
        assertDisplay("2+3×4")
        press("=")
        assertDisplay("14")
    }

    @Test
    fun groupsDigitsInExpressionAndResult() {
        press("1000×1000")
        assertDisplay("1,000×1,000")
        press("=")
        assertDisplay("1,000,000")
    }

    @Test
    fun longResultCanBeScrolledToItsEnd() {
        press("99999999999999×99999999999999=")
        compose.waitForIdle()
        assertTrue(displayScroll().maxValue() > 0f)
        assertEquals(0f, displayScroll().value())

        compose.onNodeWithTag(DISPLAY_TAG).performTouchInput { repeat(3) { swipeLeft() } }
        compose.waitForIdle()
        assertEquals(displayScroll().maxValue(), displayScroll().value())
    }

    private fun displayScroll() = compose.onNodeWithTag(DISPLAY_TAG).fetchSemanticsNode()
        .config[SemanticsProperties.HorizontalScrollAxisRange]

    @Test
    fun replacesOperator() {
        press("5+×")
        assertDisplay("5×")
    }

    @Test
    fun recoversFromDivisionByZero() {
        press("8÷0=")
        compose.onNodeWithText("Can't divide by zero").assertIsDisplayed()
        assertDisplay("8÷0")
        press("<2")
        compose.onNodeWithText("Can't divide by zero").assertDoesNotExist()
        press("=")
        assertDisplay("4")
    }

    @Test
    fun historyIsNewestFirstAndGrouped() {
        press("1+1=C1000×1000=C")
        openHistory(2)
        compose.onNodeWithText("1,000,000", useUnmergedTree = true).assertIsDisplayed()
        val newest = compose.onNodeWithContentDescription("Delete 1,000×1,000").getUnclippedBoundsInRoot()
        val oldest = compose.onNodeWithContentDescription("Delete 1+1").getUnclippedBoundsInRoot()
        assertTrue(newest.top < oldest.top)
    }

    @Test
    fun reusesEntry() {
        press("2+3×4=C5+")
        openHistory(1)
        compose.onNodeWithText("2+3×4").performClick()
        compose.onNodeWithContentDescription("Delete 2+3×4").assertDoesNotExist()
        assertDisplay("2+3×4")
        press("5")
        assertDisplay("2+3×45")
    }

    @Test
    fun deletesOneEntry() {
        press("1+1=C2+2=C")
        openHistory(2)
        click("Delete 1+1")
        compose.waitUntil(5_000) { deleteButtonCount() == 1 }
        compose.onNodeWithContentDescription("Delete 2+2").assertIsDisplayed()
    }

    @Test
    fun clearsHistoryAfterConfirming() {
        press("1+1=C2+2=")
        openHistory(2)
        compose.onNodeWithText("Clear history").performClick()
        compose.onNodeWithText("Delete all").performClick()
        waitForText("No history yet")
        compose.onNodeWithText("Clear history").assertDoesNotExist()
    }

    @Test
    fun keepsHistoryAfterCancelling() {
        press("1+1=")
        openHistory(1)
        compose.onNodeWithText("Clear history").performClick()
        compose.onNodeWithText("Cancel").performClick()
        compose.onNodeWithText("Clear all history?").assertDoesNotExist()
        compose.onNodeWithContentDescription("Delete 1+1").assertIsDisplayed()
    }

    @Test
    fun emptyHistoryHasNoClearOption() {
        openHistory(0)
        compose.onNodeWithText("No history yet").assertIsDisplayed()
        compose.onNodeWithText("Clear history").assertDoesNotExist()
    }
}
