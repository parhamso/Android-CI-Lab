package com.parhamsoltani.androidcilab.history

import androidx.room.Entity
import androidx.room.PrimaryKey

/** A saved calculation. Both strings are stored without grouping commas. */
@Entity(tableName = "history")
data class HistoryEntry(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val expression: String,
    val result: String,
)
