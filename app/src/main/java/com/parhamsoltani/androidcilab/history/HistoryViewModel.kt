package com.parhamsoltani.androidcilab.history

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.parhamsoltani.androidcilab.data.HistoryEntity
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class HistoryViewModel(private val repository: HistoryRepository) : ViewModel() {
    /** All entries, newest first. Loaded eagerly so that the sheet doesn't briefly look empty when opened. */
    val entries: StateFlow<List<HistoryEntity>> =
        repository.entries.stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())

    fun delete(id: Long) {
        viewModelScope.launch { repository.delete(id) }
    }

    fun clear() {
        viewModelScope.launch { repository.clear() }
    }
}
