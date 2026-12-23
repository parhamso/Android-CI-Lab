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
import com.parhamsoltani.androidcilab.history.HistoryDatabase
import com.parhamsoltani.androidcilab.ui.theme.AndroidCILabTheme

class MainActivity : ComponentActivity() {
    private val viewModel: CalculatorViewModel by viewModels {
        viewModelFactory {
            initializer {
                CalculatorViewModel(
                    HistoryDatabase.getInstance(applicationContext).historyDao(),
                    createSavedStateHandle(),
                )
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            AndroidCILabTheme {
                CalculatorScreen(viewModel)
            }
        }
    }
}
