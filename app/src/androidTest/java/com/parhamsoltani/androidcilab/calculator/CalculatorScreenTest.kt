package com.parhamsoltani.androidcilab.calculator

import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertTextEquals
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
import com.parhamsoltani.androidcilab.data.AppDatabase
import com.parhamsoltani.androidcilab.history.HistoryRepository
import com.parhamsoltani.androidcilab.history.HistoryViewModel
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

    private lateinit var database: AppDatabase

    @Before
    fun setUp() {
        database = Room.inMemoryDatabaseBuilder(
            InstrumentationRegistry.getInstrumentation().targetContext,
            AppDatabase::class.java,
        ).build()
        val repository = HistoryRepository(database.historyDao())
        val viewModel = CalculatorViewModel(repository, SavedStateHandle())
        val historyViewModel = HistoryViewModel(repository)
        compose.setContent { AndroidCILabTheme { CalculatorScreen(viewModel, historyViewModel) } }
    }

    @After
    fun tearDown() = database.close()

    private fun press(keys: String) = compose.pressKeys(keys)

    private fun assertDisplay(text: String) {
        compose.onNodeWithTag(DISPLAY_TAG).assertTextEquals(text)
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
    fun reusesEntry() {
        press("2+3×4=C5+")
        compose.onNodeWithContentDescription("History").performClick()
        compose.waitUntil(5_000) { compose.onAllNodes(hasText("2+3×4")).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText("2+3×4").performClick()
        compose.onNodeWithContentDescription("Delete 2+3×4").assertDoesNotExist()
        assertDisplay("2+3×4")
        press("5")
        assertDisplay("2+3×45")
    }
}
