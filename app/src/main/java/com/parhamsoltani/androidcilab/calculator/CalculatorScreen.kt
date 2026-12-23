package com.parhamsoltani.androidcilab.calculator

import androidx.annotation.StringRes
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.parhamsoltani.androidcilab.R
import com.parhamsoltani.androidcilab.history.HistorySheet
import com.parhamsoltani.androidcilab.history.HistoryViewModel
import com.parhamsoltani.androidcilab.ui.theme.AndroidCILabTheme

const val DISPLAY_TAG = "display"

@Composable
fun CalculatorScreen(viewModel: CalculatorViewModel, historyViewModel: HistoryViewModel) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    CalculatorScreen(state, viewModel::onIntent) {
        HistorySheet(
            viewModel = historyViewModel,
            onReuse = { viewModel.onIntent(CalculatorIntent.ReuseExpression(it)) },
            onDismiss = { viewModel.onIntent(CalculatorIntent.CloseHistory) },
        )
    }
}

@Composable
private fun CalculatorScreen(
    state: CalculatorState,
    onIntent: (CalculatorIntent) -> Unit,
    historySheet: @Composable () -> Unit,
) {
    // Expressions read left to right in every language.
    CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {
        Scaffold(Modifier.fillMaxSize()) { innerPadding ->
            BoxWithConstraints(Modifier.padding(innerPadding).padding(12.dp)) {
                if (maxWidth > maxHeight) {
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Display(state, onIntent, Modifier.weight(1f).fillMaxHeight())
                        Keypad(onIntent, Modifier.weight(1f).fillMaxHeight())
                    }
                } else {
                    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Display(state, onIntent, Modifier.weight(1f).fillMaxWidth())
                        Keypad(onIntent, Modifier.weight(2f).fillMaxWidth())
                    }
                }
            }
        }
        if (state.isHistoryOpen) historySheet()
    }
}

@Composable
private fun Display(
    state: CalculatorState,
    onIntent: (CalculatorIntent) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier, horizontalAlignment = Alignment.End) {
        IconButton(onClick = { onIntent(CalculatorIntent.OpenHistory) }) {
            Icon(painterResource(R.drawable.ic_history), stringResource(R.string.history_title))
        }
        Spacer(Modifier.weight(1f))
        ScrollableNumbers(
            text = groupDigits(state.sourceExpression.orEmpty()),
            style = MaterialTheme.typography.titleLarge,
            showEnd = true,
        )
        ScrollableNumbers(
            text = groupDigits(state.input),
            style = MaterialTheme.typography.displayMedium,
            // Show where the user is typing, but the most significant digits of a result.
            showEnd = !state.isResult,
            modifier = Modifier
                .testTag(DISPLAY_TAG)
                .semantics { if (state.isResult) liveRegion = LiveRegionMode.Polite },
        )
        Text(
            text = state.error?.let { stringResource(it.messageRes) }.orEmpty(),
            color = MaterialTheme.colorScheme.error,
            style = MaterialTheme.typography.bodyLarge,
            modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
        )
    }
}

@Composable
private fun ScrollableNumbers(
    text: String,
    style: TextStyle,
    showEnd: Boolean,
    modifier: Modifier = Modifier,
) {
    val scrollState = rememberScrollState()
    LaunchedEffect(text, showEnd, scrollState.maxValue) {
        scrollState.scrollTo(if (showEnd) scrollState.maxValue else 0)
    }
    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.CenterEnd) {
        Text(text, modifier.horizontalScroll(scrollState), style = style, maxLines = 1, softWrap = false)
    }
}

@get:StringRes
private val CalculatorError.messageRes: Int
    get() = when (this) {
        CalculatorError.INCOMPLETE, CalculatorError.INVALID -> R.string.error_incomplete
        CalculatorError.DIVISION_BY_ZERO -> R.string.error_division_by_zero
        CalculatorError.TOO_LARGE -> R.string.error_too_large
    }

private val KEY_ROWS = listOf("C<÷", "789×", "456−", "123+", "0.=")

@Composable
private fun Keypad(onIntent: (CalculatorIntent) -> Unit, modifier: Modifier = Modifier) {
    Column(modifier, verticalArrangement = Arrangement.spacedBy(8.dp)) {
        for (row in KEY_ROWS) {
            Row(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                for ((index, symbol) in row.withIndex()) {
                    // Rows with three keys have a double-width first key.
                    val isWide = row.length == 3 && index == 0
                    Key(symbol, onIntent, Modifier.weight(if (isWide) 2f else 1f).fillMaxHeight())
                }
            }
        }
    }
}

@Composable
private fun Key(symbol: Char, onIntent: (CalculatorIntent) -> Unit, modifier: Modifier = Modifier) {
    val intent = when (symbol) {
        'C' -> CalculatorIntent.Clear
        '=' -> CalculatorIntent.Evaluate
        '<' -> CalculatorIntent.Press(InputKey.Backspace)
        '.' -> CalculatorIntent.Press(InputKey.DecimalPoint)
        in '0'..'9' -> CalculatorIntent.Press(InputKey.Digit(symbol))
        else -> CalculatorIntent.Press(InputKey.Operator(symbol))
    }
    val label = when (symbol) {
        'C' -> stringResource(R.string.key_clear)
        '=' -> stringResource(R.string.key_equals)
        '<' -> stringResource(R.string.key_backspace)
        '.' -> stringResource(R.string.key_decimal_point)
        PLUS -> stringResource(R.string.key_plus)
        MINUS -> stringResource(R.string.key_minus)
        TIMES -> stringResource(R.string.key_times)
        DIVIDE -> stringResource(R.string.key_divide)
        else -> symbol.toString()
    }
    val colors = when (symbol) {
        '=' -> ButtonDefaults.buttonColors()
        in '0'..'9', '.' -> ButtonDefaults.filledTonalButtonColors(
            containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
            contentColor = MaterialTheme.colorScheme.onSurface,
        )
        else -> ButtonDefaults.filledTonalButtonColors()
    }
    FilledTonalButton(
        onClick = { onIntent(intent) },
        modifier = modifier.semantics { contentDescription = label },
        colors = colors,
        contentPadding = PaddingValues(0.dp),
    ) {
        if (symbol == '<') {
            Icon(painterResource(R.drawable.ic_backspace), contentDescription = null)
        } else {
            Text(symbol.toString(), style = MaterialTheme.typography.headlineSmall)
        }
    }
}

@Preview
@Composable
private fun CalculatorScreenPreview() {
    AndroidCILabTheme {
        CalculatorScreen(CalculatorState(input = "1234567+1000"), onIntent = {}, historySheet = {})
    }
}
