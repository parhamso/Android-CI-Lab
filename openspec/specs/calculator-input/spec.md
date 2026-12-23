# calculator-input Specification

## Purpose

Defines how keypad presses build, correct and clear the current expression, so that users can enter calculations quickly and most malformed input is prevented.

## Requirements

### Requirement: Keypad entry
The system SHALL provide keys for the digits 0-9, decimal point, `+`, `−`, `×`, `÷`, backspace, clear and `=`. Digit, decimal point and operator keys SHALL only change the end of the expression.

#### Scenario: Building an expression
- **WHEN** the user presses `2`, `+`, `3`, `×`, `4`
- **THEN** the display shows `2+3×4`

### Requirement: Digit grouping
Wherever a number is shown, in the expression, the result or the history, the system SHALL separate every three digits before the decimal point with a comma. Digits after the decimal point SHALL NOT be grouped. Commas are display only: users never type or delete them.

#### Scenario: Grouping while typing
- **WHEN** the user enters `1234567+1000`
- **THEN** the display shows `1,234,567+1,000`

#### Scenario: Decimals are not grouped
- **WHEN** the user enters `1234.56789`
- **THEN** the display shows `1,234.56789`

#### Scenario: Regrouping after backspace
- **WHEN** the display shows `1,234` and the user presses backspace
- **THEN** the display shows `123`

#### Scenario: Negative numbers
- **WHEN** the user enters `−123456`
- **THEN** the display shows `−123,456`

#### Scenario: Grouping in results and history
- **WHEN** the user evaluates `1000×1000` and opens the history
- **THEN** the result was shown as `1,000,000` and the entry shows `1,000×1,000` and `1,000,000`

### Requirement: Operator replacement
When the expression ends in an operator, pressing another operator SHALL replace it, except where `−` starts a negative number.

#### Scenario: Replacing a trailing operator
- **WHEN** the expression is `5+` and the user presses `×`
- **THEN** the expression becomes `5×`

#### Scenario: Replacing plus with minus
- **WHEN** the expression is `5+` and the user presses `−`
- **THEN** the expression becomes `5−`

#### Scenario: Pressing the same operator again
- **WHEN** the expression is `5−` and the user presses `−`
- **THEN** the expression remains `5−`

#### Scenario: Replacing an operator followed by a negative sign
- **WHEN** the expression is `5×−` and the user presses `+`
- **THEN** the expression becomes `5+`

### Requirement: Negative number entry
Pressing `−` SHALL start a negative number when the expression is empty or ends in `×` or `÷`.

#### Scenario: Negative at the start
- **WHEN** the expression is empty and the user presses `−`
- **THEN** the expression becomes `−`

#### Scenario: Negative after multiplication
- **WHEN** the expression is `5×` and the user presses `−` then `3`
- **THEN** the expression becomes `5×−3`

#### Scenario: Repeating the negative sign
- **WHEN** the expression is `5×−` and the user presses `−`
- **THEN** the expression remains `5×−`

### Requirement: Operators need a preceding number
The system SHALL ignore `+`, `×` and `÷` when the expression is empty or is only a leading `−`.

#### Scenario: Operator on an empty expression
- **WHEN** the expression is empty and the user presses `×`
- **THEN** the expression remains empty

#### Scenario: Operator after a lone minus
- **WHEN** the expression is `−` and the user presses `+`
- **THEN** the expression remains `−`

### Requirement: Decimal point entry
Each number SHALL contain at most one decimal point. A decimal point pressed where no number has started SHALL be entered as `0.`.

#### Scenario: Second decimal point
- **WHEN** the expression is `1.5` and the user presses the decimal point
- **THEN** the expression remains `1.5`

#### Scenario: Decimal point after an operator
- **WHEN** the expression is `5+` and the user presses the decimal point
- **THEN** the expression becomes `5+0.`

#### Scenario: Operator after an unfinished decimal
- **WHEN** the expression is `5.` and the user presses `+`
- **THEN** the expression becomes `5+`

### Requirement: No redundant leading zeros
A digit pressed after a number that is only `0` SHALL replace that `0`.

#### Scenario: Digit after zero
- **WHEN** the expression is `5+0` and the user presses `7`
- **THEN** the expression becomes `5+7`

### Requirement: Backspace and clear
Backspace SHALL remove the last character of the expression, and clear SHALL remove the whole expression. Neither SHALL affect the history.

#### Scenario: Backspace
- **WHEN** the expression is `12+3` and the user presses backspace
- **THEN** the expression becomes `12+`

#### Scenario: Backspace on an empty expression
- **WHEN** the expression is empty and the user presses backspace
- **THEN** the expression remains empty

#### Scenario: Clear
- **WHEN** the expression is `12+3` and the user presses clear
- **THEN** the expression becomes empty

### Requirement: Input after a result
After a successful calculation the result SHALL become the current input. A digit or decimal point SHALL then start a new expression, an operator SHALL continue from the result, and backspace SHALL edit the result.

#### Scenario: Digit after a result
- **WHEN** the result `15` is shown and the user presses `7`
- **THEN** the expression becomes `7`

#### Scenario: Operator after a result
- **WHEN** the result `15` is shown and the user presses `+`
- **THEN** the expression becomes `15+`

#### Scenario: Backspace after a result
- **WHEN** the result `15` is shown and the user presses backspace
- **THEN** the expression becomes `1`

### Requirement: Input after an error
When a calculation fails, the expression SHALL remain editable. The next key press other than `=` SHALL clear the error message and apply normally.

#### Scenario: Correcting a division by zero
- **WHEN** `8÷0` has produced an error and the user presses backspace then `2`
- **THEN** the error message is gone and the expression is `8÷2`

### Requirement: Input survives interruption
The system SHALL keep the current input when the screen rotates or when the system stops the app in the background and the user returns to it.

#### Scenario: Rotation
- **WHEN** the expression is `12+3` and the device is rotated
- **THEN** the expression is still `12+3`

#### Scenario: App stopped by the system
- **WHEN** the expression is `12+3` and the user returns after the system stopped the app in the background
- **THEN** the expression is still `12+3`
