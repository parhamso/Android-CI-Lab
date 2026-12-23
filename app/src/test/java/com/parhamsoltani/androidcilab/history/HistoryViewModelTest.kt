package com.parhamsoltani.androidcilab.history

import com.parhamsoltani.androidcilab.data.FakeHistoryDao
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class HistoryViewModelTest {
    private val repository = HistoryRepository(FakeHistoryDao())
    private lateinit var viewModel: HistoryViewModel

    private val entries get() = viewModel.entries.value
    private val calculations get() = entries.map { it.expression to it.result }

    @Before
    fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
        viewModel = HistoryViewModel(repository)
    }

    @After
    fun tearDown() = Dispatchers.resetMain()

    @Test
    fun entriesAreNewestFirst() = runTest {
        repository.save("1+1", "2")
        repository.save("2+2", "4")
        assertEquals(listOf("2+2" to "4", "1+1" to "2"), calculations)
    }

    @Test
    fun deleteRemovesOnlyThatEntry() = runTest {
        repository.save("1+1", "2")
        repository.save("2+2", "4")
        viewModel.delete(entries.last().id)
        assertEquals(listOf("2+2" to "4"), calculations)
    }

    @Test
    fun clearRemovesAllEntries() = runTest {
        repository.save("1+1", "2")
        repository.save("2+2", "4")
        viewModel.clear()
        assertTrue(entries.isEmpty())
    }
}
