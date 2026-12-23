# Tasks

## 1. Baseline

- [x] 1.1 Run `./gradlew testDebugUnitTest connectedDebugAndroidTest` before any edits; verify all tests pass, and record their names for task 5.1
- [x] 1.2 Build the debug APK and keep a copy outside the project for task 5.3; verify it installs and opens

## 2. Moves and renames

- [x] 2.1 Move the Room classes to `data` as `HistoryEntity`, `HistoryDao` and `AppDatabase`, keeping the database file name, table and version, and update their uses; verify `./gradlew assembleDebug` succeeds
- [x] 2.2 Merge the engine, input rules and digit grouping into `CalculatorEngine.kt`, and their tests into `CalculatorEngineTest`; verify every original case is present and passes
- [x] 2.3 Move the calculator state and intents into `CalculatorViewModel.kt`; verify `./gradlew testDebugUnitTest connectedDebugAndroidTest` passes with behavior unchanged

## 3. History split

- [x] 3.1 Add `HistoryRepository` and use it in `CalculatorViewModel` instead of the DAO, moving the fake DAO to the `data` test package; verify the unit tests pass
- [x] 3.2 Add `HistoryViewModel` with `HistoryViewModelTest`; verify tests pass for newest-first order, deleting one entry and clearing all
- [x] 3.3 Connect `HistorySheet` to `HistoryViewModel`, with reuse and dismiss as callbacks, and create both ViewModels in `MainActivity`. Remove the history list, delete and clear from `CalculatorViewModel` and update its tests; verify the unit tests pass, including which calculations are saved and reuse
- [x] 3.4 Move the sheet's UI tests to `HistorySheetTest`, inserting entries through the DAO, and keep reuse in `CalculatorScreenTest`; verify `./gradlew connectedDebugAndroidTest` passes

## 4. History previews

- [x] 4.1 Extract `HistoryContent` and add previews with entries and empty; verify `HistorySheetTest` passes and both previews render in Android Studio (ask the user to check if the IDE isn't available)

## 5. Final checks

- [x] 5.1 Compare the source and test files with the layouts in design.md and the tests with the names from task 1.1; verify the files match and every original case is still covered
- [x] 5.2 Run `./gradlew testDebugUnitTest lintDebug assembleRelease connectedDebugAndroidTest`; verify all succeed with no new lint errors
- [x] 5.3 On an emulator, install the APK from task 1.2, save a calculation, then install the new debug build over it without uninstalling; verify the entry is still there and can be reused and deleted
