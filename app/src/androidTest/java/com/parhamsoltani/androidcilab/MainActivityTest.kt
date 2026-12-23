package com.parhamsoltani.androidcilab

import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithTag
import com.parhamsoltani.androidcilab.calculator.DISPLAY_TAG
import com.parhamsoltani.androidcilab.calculator.pressKeys
import org.junit.Rule
import org.junit.Test

class MainActivityTest {
    @get:Rule
    val compose = createAndroidComposeRule<MainActivity>()

    @Test
    fun inputSurvivesRecreation() {
        compose.pressKeys("12+3")
        compose.activityRule.scenario.recreate()
        compose.onNodeWithTag(DISPLAY_TAG).assertTextEquals("12+3")
    }
}
