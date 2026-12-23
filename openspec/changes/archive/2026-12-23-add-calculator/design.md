# Design

## Context

See proposal.md for motivation. The project is a single `app` module from the Compose template: AGP 9.5.3 with its built-in Kotlin support (Kotlin 2.2.10), Gradle 9.6.0, minSdk 25, targetSdk 37. `AndroidCILabTheme` already follows the system theme. There is no ViewModel, database or annotation processing yet.

## Goals / Non-Goals

**Goals:**
- One-way data flow: the UI sends intents and renders one state.
- Calculation and input rules in plain Kotlin, testable without Android.
- As few types and dependencies as the features allow.

**Non-Goals:**
- Extra modules, a DI framework, use cases, a repository layer or a generic MVI base class.
- Localized number formats: the decimal separator is always `.` and the grouping separator is always `,`.

## Decisions

### Structure

```
  CalculatorScreen / HistorySheet
        |  CalculatorIntent            ^  StateFlow<CalculatorState>
        v                              |
  CalculatorViewModel -----------------+
        |            |               |
        v            v               v
   InputRules    Calculator      HistoryDao (Room)
   (pure)        (pure)
```

One ViewModel serves both the screen and the history sheet. It receives `HistoryDao` and `SavedStateHandle` in its constructor. `MainActivity` creates it with `by viewModels` and a small factory, and the database is a lazily created singleton.

*Alternatives:* a repository and use cases would only forward calls to one DAO. Hilt would add a plugin and annotations to supply a single dependency.

### State and intents

`CalculatorState` holds the input string, whether that input is a fresh result, the expression that produced it, an optional error, the history list, and whether the history sheet is open. `CalculatorIntent` is a sealed interface covering key presses and history actions, handled by a single `onIntent` function.

Errors are stored as an enum and mapped to string resources in the UI. The clear confirmation dialog's visibility is local UI state, because nothing outside the sheet needs it.

The input, fresh-result flag and source expression go in `SavedStateHandle`. History comes from the DAO's `Flow`, so inserts and deletes reach the UI without manual updates.

### Expression as a string

The expression is one string using the symbols `+ − × ÷` and no grouping commas, shared by the engine, saved state and database. Input rules are a pure function from the current input and key to the new input.

*Alternative:* a token list makes some rules more explicit, but needs conversion for display, saving and storage.

### Grouping commas only in the UI

A pure function adds commas to the integer part of each number just before the text is shown. The display and history rows both use it. Input rules, the parser and stored data never see commas, so backspace always removes a real character and reused entries need no cleaning.

*Alternative:* storing commas in the expression would require regrouping after every key press and stripping them before parsing.

### Hand-written parser

```
expression = term   (("+" | "−") term)*
term       = factor (("×" | "÷") factor)*
factor     = "−"? number
```

A small recursive descent parser evaluates while it reads and returns a sealed success or error result. Although the keypad blocks most malformed input, the engine returns an "invalid" error for anything it can't parse, and the UI shows it with the incomplete expression message.

*Alternative:* an expression library would be a dependency for three grammar rules.

### Numbers

Operations use `BigDecimal` with `MathContext(34, HALF_UP)`. The 10^30 limit is checked on the final result before formatting, which keeps every whole-number result exact and avoids expanding huge numbers to plain text.

For formatting, the result is rounded to 15 significant digits, or to its number of integer digits if that is larger. It is also limited to 30 decimal places, then trailing zeros are stripped. Output uses `toPlainString`, with `−` as the minus sign so a result can be used as input.

*Alternatives:* `Double` shows binary rounding errors. Scientific notation would add exponents to the input rules and parser, where backspace could leave fragments such as `1E+`.

### Storage

One Room table: auto-generated id, expression and result. Sorting by id descending gives newest first, so no timestamp is needed. The DAO has an observing query, insert, delete by id and delete all. The database starts at version 1 with schema export turned off.

### Versions

| Library | Version | Note |
|---|---|---|
| Room | 2.8.5 | Latest 2.x. Room 3 has new coordinates and nothing this app needs |
| KSP | 2.3.16 | Latest published. Room's compiler needs it |
| Lifecycle | 2.11.1 | Adds `lifecycle-runtime-compose` for `collectAsStateWithLifecycle` |
| Coroutines test | Same as the resolved coroutines version | Tests only |

These versions exist in the repositories, but the combination has not been built yet. The first task group checks it before any feature work.

### Testing

- **Unit:** engine, input rules, digit grouping, and the ViewModel with an in-memory fake DAO.
- **UI:** the real screen and ViewModel with an in-memory Room database, so tests are isolated and cover the DAO too.

## Risks / Trade-offs

- [KSP or Room may not work with AGP 9.5.3's built-in Kotlin] → Build a minimal database first. If it fails, try other compatible versions before continuing, and don't turn off built-in Kotlin without asking the user.
- [The template's Espresso 3.5.1 may not work on recent Android versions] → Run one Compose UI test during setup and update the AndroidX test libraries if needed.
- [Rounding a displayed result loses precision when the user continues from it] → Accepted: 15 significant digits is enough here, and the user always continues from exactly what is shown.
- [Reusing an entry discards half-typed input] → Accepted during exploration in exchange for a simpler rule.
- [Without exported schemas, a later migration has no recorded version 1] → Turn on schema export before the first schema change.
- [Release builds shrink code, which could affect Room] → Build the release variant during final checks.
