package com.parhamsoltani.androidcilab.history

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.room.Room
import androidx.test.platform.app.InstrumentationRegistry
import com.parhamsoltani.androidcilab.data.AppDatabase
import com.parhamsoltani.androidcilab.data.HistoryEntity
import com.parhamsoltani.androidcilab.ui.theme.AndroidCILabTheme
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test

class HistorySheetTest {
    @get:Rule
    val compose = createComposeRule()

    private lateinit var database: AppDatabase

    @Before
    fun setUp() {
        database = Room.inMemoryDatabaseBuilder(
            InstrumentationRegistry.getInstrumentation().targetContext,
            AppDatabase::class.java,
        ).build()
    }

    @After
    fun tearDown() = database.close()

    /** Saves [calculations] from oldest to newest, then shows the sheet and waits until they have loaded. */
    private fun showSheet(vararg calculations: Pair<String, String>) {
        val dao = database.historyDao()
        runBlocking {
            for ((expression, result) in calculations) {
                dao.insert(HistoryEntity(expression = expression, result = result))
            }
        }
        val viewModel = HistoryViewModel(HistoryRepository(dao))
        compose.setContent {
            AndroidCILabTheme { HistorySheet(viewModel, onReuse = {}, onDismiss = {}) }
        }
        compose.waitUntil(5_000) { deleteButtonCount() == calculations.size }
    }

    private fun deleteButtonCount() = compose
        .onAllNodes(hasContentDescription("Delete ", substring = true))
        .fetchSemanticsNodes().size

    @Test
    fun historyIsNewestFirstAndGrouped() {
        showSheet("1+1" to "2", "1000×1000" to "1000000")
        compose.onNodeWithText("1,000,000", useUnmergedTree = true).assertIsDisplayed()
        val newest = compose.onNodeWithContentDescription("Delete 1,000×1,000").getUnclippedBoundsInRoot()
        val oldest = compose.onNodeWithContentDescription("Delete 1+1").getUnclippedBoundsInRoot()
        assertTrue(newest.top < oldest.top)
    }

    @Test
    fun deletesOneEntry() {
        showSheet("1+1" to "2", "2+2" to "4")
        compose.onNodeWithContentDescription("Delete 1+1").performClick()
        compose.waitUntil(5_000) { deleteButtonCount() == 1 }
        compose.onNodeWithContentDescription("Delete 2+2").assertIsDisplayed()
    }

    @Test
    fun clearsHistoryAfterConfirming() {
        showSheet("1+1" to "2", "2+2" to "4")
        compose.onNodeWithText("Clear history").performClick()
        compose.onNodeWithText("Delete all").performClick()
        compose.waitUntil(5_000) {
            compose.onAllNodes(hasText("No history yet")).fetchSemanticsNodes().isNotEmpty()
        }
        compose.onNodeWithText("Clear history").assertDoesNotExist()
    }

    @Test
    fun keepsHistoryAfterCancelling() {
        showSheet("1+1" to "2")
        compose.onNodeWithText("Clear history").performClick()
        compose.onNodeWithText("Cancel").performClick()
        compose.onNodeWithText("Clear all history?").assertDoesNotExist()
        compose.onNodeWithContentDescription("Delete 1+1").assertIsDisplayed()
    }

    @Test
    fun emptyHistoryHasNoClearOption() {
        showSheet()
        compose.onNodeWithText("No history yet").assertIsDisplayed()
        compose.onNodeWithText("Clear history").assertDoesNotExist()
    }
}
