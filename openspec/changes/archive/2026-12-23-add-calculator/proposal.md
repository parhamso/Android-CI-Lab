# Proposal

## Why

The app is still the untouched Compose template and does nothing useful. This change turns it into a simple calculator that evaluates whole expressions and remembers past calculations so they can be reused.

## What Changes

- Replace the template greeting with a single calculator screen: display, keypad and history access.
- Build expressions from the keypad, editing only at the end, with rules that prevent most malformed input.
- Show numbers with a comma between every three digits, such as `1,234,567`.
- Evaluate addition, subtraction, multiplication and division with standard precedence, decimals and negative numbers.
- Show clear messages for incomplete expressions, division by zero and results that are too large, without losing the expression.
- Save successful calculations on the device, and let users view, reuse, delete and clear them.
- Follow the system light or dark setting.
- Add unit tests for the engine, input rules and state handling, and UI tests for the main flows.

Out of scope: parentheses, percent, a movable cursor, pasting or system keyboard input, an in-app theme switch, history search or size limits, and CI setup.

## Capabilities

### New Capabilities

- `calculator-input`: How key presses build, correct and clear the current expression, including behavior after a result or error.
- `expression-evaluation`: How an expression is calculated, how results are presented, and which errors are reported.
- `calculation-history`: Saving, viewing, reusing, deleting and clearing past calculations.
- `app-theme`: How the app's appearance follows the system light or dark setting.

### Modified Capabilities

None.

## Impact

- **Code**: `MainActivity.kt` is rewritten; new calculator, history and UI files are added in the existing `app` module. The template example tests are removed.
- **Dependencies**: adds Room, KSP (build time only), Lifecycle's Compose runtime support, and the coroutines test library (tests only). AndroidX test libraries may need updating.
- **Data**: introduces a local database. There is no existing user data to migrate.
