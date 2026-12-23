package com.parhamsoltani.androidcilab.history

import com.parhamsoltani.androidcilab.data.HistoryDao
import com.parhamsoltani.androidcilab.data.HistoryEntity
import kotlinx.coroutines.flow.Flow

class HistoryRepository(private val dao: HistoryDao) {
    /** All entries, newest first. */
    val entries: Flow<List<HistoryEntity>> = dao.observeAll()

    /** Saves a calculation. Both strings must have no grouping commas. */
    suspend fun save(expression: String, result: String) =
        dao.insert(HistoryEntity(expression = expression, result = result))

    suspend fun delete(id: Long) = dao.delete(id)

    suspend fun clear() = dao.deleteAll()
}
