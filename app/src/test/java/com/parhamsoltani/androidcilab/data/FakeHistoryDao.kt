package com.parhamsoltani.androidcilab.data

import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.update

class FakeHistoryDao : HistoryDao {
    private val entries = MutableStateFlow(emptyList<HistoryEntity>())
    private var nextId = 1L

    override fun observeAll(): Flow<List<HistoryEntity>> = entries
    override suspend fun insert(entry: HistoryEntity) =
        entries.update { listOf(entry.copy(id = nextId++)) + it }
    override suspend fun delete(id: Long) =
        entries.update { list -> list.filterNot { it.id == id } }
    override suspend fun deleteAll() = entries.update { emptyList() }
}
