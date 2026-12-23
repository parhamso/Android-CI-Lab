# Tasks

## 1. Build setup

- [ ] 1.1 Add KSP, Room, `lifecycle-runtime-compose` and `kotlinx-coroutines-test` to the version catalog and `app/build.gradle.kts`, using the versions in design.md; verify `./gradlew assembleDebug` succeeds
- [ ] 1.2 Add the history entity, DAO and database; verify `./gradlew assembleDebug` succeeds with Room's generated code
- [ ] 1.3 Replace the template instrumented test with a minimal Compose UI test, updating AndroidX test libraries if needed; verify it passes on an emulator with `./gradlew connectedDebugAndroidTest`

## 2. Calculation engine

- [ ] 2.1 Implement the parser and evaluator with its sealed result type, and remove the template unit test; verify unit tests pass for precedence, left-to-right order, negatives, decimals, division by zero, and incomplete and invalid expressions
- [ ] 2.2 Implement result formatting and the size limit; verify unit tests pass for every "Result format" and "Result too large" scenario that doesn't involve the screen, plus very small results

## 3. Input rules

- [ ] 3.1 Implement the pure input function for digits, decimal point, operators and backspace; verify unit tests cover every scenario from "Operator replacement" through "Backspace and clear" in the calculator-input spec

- [ ] 3.2 Implement the pure display function that adds grouping commas; verify unit tests cover whole numbers, decimals, an unfinished decimal such as `1234.`, negatives, and expressions with several numbers

## 4. State handling

- [ ] 4.1 Add the state, intents and ViewModel for key presses, evaluation and errors, with input kept in `SavedStateHandle`; verify unit tests pass for input after a result, input after an error, empty `=`, and restoring saved input
- [ ] 4.2 Add history saving, reuse, delete, clear and open/close handling to the ViewModel; verify unit tests with a fake DAO cover which calculations are saved and each history action

## 5. Calculator screen

- [ ] 5.1 Build the display and keypad with string resources, accessibility labels and a horizontally scrolling display, and connect them in `MainActivity` in place of the greeting; verify UI tests pass for calculating `2+3×4`, showing `1000×1000` and its result with commas, replacing an operator, and recovering from `8÷0`
- [ ] 5.2 Make the layout usable in portrait and landscape; verify a UI test confirms the input survives activity recreation, and check on an emulator that every key is reachable in both orientations

## 6. History sheet

- [ ] 6.1 Build the history sheet with comma-grouped entries, empty message, reuse and per-row delete; verify UI tests pass for order, grouping, reuse and delete
- [ ] 6.2 Add clear history with a confirmation dialog; verify UI tests pass for confirming, cancelling, and hiding the option when history is empty

## 7. Final checks

- [ ] 7.1 Check the calculator, history sheet and dialog in light and dark mode on an emulator, including switching while an expression is entered; verify text is readable and the expression is kept
- [ ] 7.2 Run `./gradlew testDebugUnitTest lintDebug assembleRelease` and `./gradlew connectedDebugAndroidTest`; verify all succeed with no new lint errors
- [ ] 7.3 Save a calculation, force stop the app and reopen it; verify the history entry is still there
