package com.parhamsoltani.androidcilab.data

import androidx.room.Entity
import androidx.room.PrimaryKey

/** A saved calculation. Both strings are stored without grouping commas. */
@Entity(tableName = "history")
data class HistoryEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val expression: String,
    val result: String,
)
