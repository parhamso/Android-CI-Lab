# calculation-history Specification

## Purpose

Defines how successful calculations are saved on the device and how users view, reuse, delete and clear them.

## Requirements

### Requirement: Saving calculations
The system SHALL save the expression and result of every successful calculation that contains an operation, including repeats. Failed calculations and plain numbers SHALL NOT be saved.

#### Scenario: Successful calculation
- **WHEN** the user evaluates `2+3×4`
- **THEN** the history contains an entry with `2+3×4` and `14`

#### Scenario: Repeated calculation
- **WHEN** the user evaluates `2+2` on two occasions
- **THEN** the history contains two entries for `2+2`

#### Scenario: Failed calculation
- **WHEN** the user evaluates `8÷0`
- **THEN** no entry is added

#### Scenario: Plain number
- **WHEN** the user presses `=` on `−5`
- **THEN** no entry is added

### Requirement: History persistence
Saved calculations SHALL remain available after the app is closed and reopened.

#### Scenario: Reopening the app
- **WHEN** the user has saved calculations, closes the app and opens it again
- **THEN** the history shows the same entries

### Requirement: Viewing history
The user SHALL be able to open the history from the calculator screen and see each entry's expression and result, newest first.

#### Scenario: Order of entries
- **WHEN** the user evaluates `1+1`, then `2+2`, and opens the history
- **THEN** `2+2` is listed above `1+1`

#### Scenario: Empty history
- **WHEN** the user opens the history and there are no entries
- **THEN** a message says that there is no history and no clear option is shown

### Requirement: Reusing a calculation
Selecting a history entry SHALL replace the current input with that entry's expression, clear any error message and close the history.

#### Scenario: Reusing an entry
- **WHEN** the current input is `5+` and the user selects the entry `2+3×4`
- **THEN** the history closes and the expression is `2+3×4`

#### Scenario: Editing a reused expression
- **WHEN** the user has just reused `2+3×4` and presses `5`
- **THEN** the expression becomes `2+3×45`

### Requirement: Deleting one calculation
The user SHALL be able to delete a single history entry without confirmation. Other entries and the current input SHALL NOT change.

#### Scenario: Deleting an entry
- **WHEN** the history contains `1+1` and `2+2` and the user deletes `1+1`
- **THEN** only `2+2` remains

### Requirement: Clearing history
The user SHALL be able to delete all history entries at once, after confirming.

#### Scenario: Confirming
- **WHEN** the user chooses to clear the history and confirms
- **THEN** all entries are deleted and the empty history message is shown

#### Scenario: Cancelling
- **WHEN** the user chooses to clear the history and cancels
- **THEN** all entries remain
