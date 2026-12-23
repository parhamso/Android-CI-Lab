package com.parhamsoltani.androidcilab

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.parhamsoltani.androidcilab.calculator.CalculatorScreen
import com.parhamsoltani.androidcilab.calculator.CalculatorViewModel
import com.parhamsoltani.androidcilab.data.AppDatabase
import com.parhamsoltani.androidcilab.history.HistoryRepository
import com.parhamsoltani.androidcilab.history.HistoryViewModel
import com.parhamsoltani.androidcilab.ui.theme.AndroidCILabTheme

class MainActivity : ComponentActivity() {
    private val factory = viewModelFactory {
        initializer { CalculatorViewModel(historyRepository(), createSavedStateHandle()) }
        initializer { HistoryViewModel(historyRepository()) }
    }
    private val calculatorViewModel: CalculatorViewModel by viewModels { factory }
    private val historyViewModel: HistoryViewModel by viewModels { factory }

    private fun historyRepository() =
        HistoryRepository(AppDatabase.getInstance(applicationContext).historyDao())

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            AndroidCILabTheme {
                CalculatorScreen(calculatorViewModel, historyViewModel)
            }
        }
    }
}
