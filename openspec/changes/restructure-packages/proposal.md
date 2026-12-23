# Proposal

## Why

The current files don't follow a clear feature and data layout: Room classes sit beside the history UI, the calculator package is split into many small files, and one ViewModel handles both features. This change gives the code a predictable structure before more is built on it, and makes the history sheet previewable in Android Studio.

## What Changes

- Organize the app into `calculator`, `history` and `data` packages with the files listed in design.md.
- Move history list, delete and clear handling out of `CalculatorViewModel` into a new `HistoryViewModel`.
- Add a `HistoryRepository` between the ViewModels and the DAO.
- Add previews of the history sheet's contents, with entries and empty.
- Reorganize the tests to mirror the new packages, keeping all existing coverage.

Out of scope: user-visible behavior, visual design, database schema, new dependencies, and moving `MainActivity` or `ui/theme`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This is a refactor, so `.openspec.yaml` sets `skip_specs: true`. The existing specs still apply unchanged.

## Impact

- **Code**: all files in `calculator` and `history`, `MainActivity.kt`, and most tests.
- **Data**: Room classes are renamed, but the database file and schema stay the same, so saved history is kept.
- **Dependencies**: none.
