package com.parhamsoltani.androidcilab.history

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.parhamsoltani.androidcilab.R
import com.parhamsoltani.androidcilab.calculator.groupDigits
import com.parhamsoltani.androidcilab.data.HistoryEntity
import com.parhamsoltani.androidcilab.ui.theme.AndroidCILabTheme

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun HistorySheet(viewModel: HistoryViewModel, onReuse: (String) -> Unit, onDismiss: () -> Unit) {
    val history by viewModel.entries.collectAsStateWithLifecycle()
    var isConfirmingClear by rememberSaveable { mutableStateOf(false) }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
    ) {
        HistoryContent(
            history = history,
            onReuse = onReuse,
            onDelete = viewModel::delete,
            onClear = { isConfirmingClear = true },
        )
    }

    if (isConfirmingClear) {
        AlertDialog(
            onDismissRequest = { isConfirmingClear = false },
            title = { Text(stringResource(R.string.history_clear_title)) },
            text = { Text(stringResource(R.string.history_clear_message)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        isConfirmingClear = false
                        viewModel.clear()
                    },
                ) { Text(stringResource(R.string.history_clear_confirm)) }
            },
            dismissButton = {
                TextButton(onClick = { isConfirmingClear = false }) {
                    Text(stringResource(R.string.history_clear_cancel))
                }
            },
        )
    }
}

/** The contents of the sheet, separate from it because the sheet's own window makes previews unreliable. */
@Composable
private fun HistoryContent(
    history: List<HistoryEntity>,
    onReuse: (String) -> Unit,
    onDelete: (Long) -> Unit,
    onClear: () -> Unit,
) {
    Column {
        Row(
            Modifier.fillMaxWidth().heightIn(min = 48.dp).padding(horizontal = 16.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(stringResource(R.string.history_title), style = MaterialTheme.typography.titleLarge)
            if (history.isNotEmpty()) {
                TextButton(onClick = onClear) {
                    Text(stringResource(R.string.history_clear))
                }
            }
        }
        if (history.isEmpty()) {
            Text(stringResource(R.string.history_empty), Modifier.padding(16.dp))
        } else {
            LazyColumn {
                items(history, key = { it.id }) { entry -> HistoryRow(entry, onReuse, onDelete) }
            }
        }
    }
}

@Composable
private fun HistoryRow(entry: HistoryEntity, onReuse: (String) -> Unit, onDelete: (Long) -> Unit) {
    val expression = groupDigits(entry.expression)
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(
            Modifier
                .weight(1f)
                .clickable { onReuse(entry.expression) }
                .padding(horizontal = 16.dp, vertical = 12.dp),
        ) {
            Text(
                expression,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodyLarge,
            )
            Text(groupDigits(entry.result), style = MaterialTheme.typography.titleLarge)
        }
        IconButton(
            onClick = { onDelete(entry.id) },
            modifier = Modifier.padding(end = 8.dp),
        ) {
            Icon(
                painterResource(R.drawable.ic_delete),
                stringResource(R.string.history_delete, expression),
            )
        }
    }
}

@Preview
@Composable
private fun HistoryContentPreview() {
    HistoryContentPreview(
        listOf(
            HistoryEntity(id = 2, expression = "1234567+1000", result = "1235567"),
            HistoryEntity(id = 1, expression = "2+3×4", result = "14"),
        )
    )
}

@Preview
@Composable
private fun EmptyHistoryContentPreview() {
    HistoryContentPreview(emptyList())
}

@Composable
private fun HistoryContentPreview(history: List<HistoryEntity>) {
    AndroidCILabTheme {
        Surface { HistoryContent(history, onReuse = {}, onDelete = {}, onClear = {}) }
    }
}
