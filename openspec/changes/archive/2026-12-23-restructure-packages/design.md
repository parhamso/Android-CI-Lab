# Design

## Context

See proposal.md for motivation. `CalculatorViewModel` currently takes `HistoryDao` directly and owns all state, including the history list. `HistorySheet` sends `CalculatorIntent`s. The original calculator design deliberately had one ViewModel and no repository; this change replaces that decision.

## Goals / Non-Goals

**Goals:**
- Main source files match the layout below exactly.
- Neither ViewModel references the other.
- Tests mirror the source packages.

**Non-Goals:**
- Gradle modules, a DI framework, use cases or repository interfaces.
- Removing every dependency between the feature packages.

## Decisions

### File layout

Paths are relative to `com/parhamsoltani/androidcilab/`. `MainActivity.kt` and `ui/theme/` don't move.

| New file | Comes from |
|---|---|
| `calculator/CalculatorScreen.kt` | same file |
| `calculator/CalculatorViewModel.kt` | same file + `CalculatorState.kt` |
| `calculator/CalculatorEngine.kt` | `Calculator.kt` + `InputRules.kt` + `DigitGrouping.kt` |
| `history/HistorySheet.kt` | same file |
| `history/HistoryViewModel.kt` | new, with logic from `CalculatorViewModel` |
| `history/HistoryRepository.kt` | new |
| `data/HistoryEntity.kt` | `history/HistoryEntry.kt` |
| `data/HistoryDao.kt` | `history/HistoryDao.kt` |
| `data/AppDatabase.kt` | `history/HistoryDatabase.kt` |

The engine file stays plain Kotlin with top-level functions, at about 170 lines.

*Alternative:* keeping state, input rules and grouping as separate files gives each a narrower job, but the user prefers three files per feature.

### Two ViewModels

```
 CalculatorScreen ------ shows -----> HistorySheet
        |                              |        |
        |        <-- onReuse(expr) ----+        |
        |        <-- onDismiss --------+        |
        v                                       v
 CalculatorViewModel                    HistoryViewModel
        | save                                  | observe, delete, clear
        +---------> HistoryRepository <---------+
                           |
                           v
                  HistoryDao / AppDatabase
```

- `CalculatorViewModel` keeps the input, result, error and `isHistoryOpen`, and saves successful calculations. Its state no longer contains the history list, and its intents no longer include delete or clear.
- `HistoryViewModel` exposes the entries as a `StateFlow` and has functions to delete one entry and clear all. It starts collecting when created, as today, so opening the sheet doesn't briefly show the empty message.
- Reusing an entry replaces the input, clears the error and closes the sheet in one state update, so `CalculatorViewModel` handles it. The intent carries the expression string rather than an entity.

`MainActivity` creates both ViewModels with `by viewModels` and passes them to `CalculatorScreen`. This needs no new dependency.

*Alternative:* letting `HistoryViewModel` own whether the sheet is open would split reuse across two ViewModels.

### Concrete repository

`HistoryRepository` is a small class that takes `HistoryDao` and offers the entries flow, save, delete and clear. `save` takes an expression and result, so `CalculatorViewModel` doesn't need the entity.

It mostly forwards calls, but gives the two ViewModels one shared entry point to history. There is no interface because tests can use a fake DAO.

### Database identity

The file name `history.db`, table name `history`, columns and version 1 stay the same. Room compares the schema, not Kotlin class names, so no migration is needed.

### Previewable sheet contents

`ModalBottomSheet` opens in its own window, which can make previews unreliable. The contents move to a private `HistoryContent` composable that takes a list and callbacks. `HistorySheet` wraps it in the bottom sheet and connects the ViewModel. Two private previews show it with entries and empty, inside `AndroidCILabTheme` and a `Surface`.

### Shared digit grouping

`HistorySheet` uses `groupDigits` from the calculator package, and `CalculatorScreen` shows `HistorySheet`, so the two packages still depend on each other. This is accepted: removing it would need a fourth package for one function.

### Test layout

| Test file | Contents |
|---|---|
| `test/calculator/CalculatorEngineTest` | All cases from `CalculatorTest`, `InputRulesTest` and `DigitGroupingTest` |
| `test/calculator/CalculatorViewModelTest` | Input, results, errors, restoring, which calculations are saved, open/close, reuse |
| `test/history/HistoryViewModelTest` | Order, delete one, clear all |
| `test/data/FakeHistoryDao` | The fake now private to `CalculatorViewModelTest`, shared by both ViewModel tests |
| `androidTest/MainActivityTest` | Unchanged |
| `androidTest/calculator/CalculatorScreenTest` | Display, keys, errors, and reuse from calculation to closed sheet |
| `androidTest/calculator/PressKeys` | Unchanged |
| `androidTest/history/HistorySheetTest` | Order and grouping, delete, confirm and cancel clearing, empty |

`HistorySheetTest` inserts entries straight into an in-memory database, so it doesn't depend on the keypad. The repository gets no test of its own because the ViewModel tests run through it, and the device tests use the real DAO.

## Risks / Trade-offs

- [Coverage could be lost while merging and moving tests] → Record the test names before starting and account for each one at the end.
- [Renaming Room classes could make saved history unreadable] → Update an installed copy of the old version and check its history.
- [Moves mixed with logic changes are hard to review] → Finish the moves and pass the tests before splitting the ViewModel.
