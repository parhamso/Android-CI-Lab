# expression-evaluation Specification

## Purpose

Defines how the calculator evaluates an expression, how it presents results, and how it reports expressions that cannot be calculated.

## Requirements

### Requirement: Arithmetic with precedence
Pressing `=` SHALL evaluate the expression, applying multiplication and division before addition and subtraction, and operators of equal precedence from left to right.

#### Scenario: Multiplication before addition
- **WHEN** the user evaluates `2+3×4`
- **THEN** the result is `14`

#### Scenario: Equal precedence from left to right
- **WHEN** the user evaluates `20÷2×5−3−2`
- **THEN** the result is `45`

### Requirement: Negative numbers
The system SHALL accept negative numbers at the start of an expression and after an operator.

#### Scenario: Leading negative
- **WHEN** the user evaluates `−5+3`
- **THEN** the result is `−2`

#### Scenario: Negative after an operator
- **WHEN** the user evaluates `5×−3`
- **THEN** the result is `−15`

### Requirement: Accurate decimals
The system SHALL calculate with decimal arithmetic, so that results do not show binary rounding errors.

#### Scenario: Adding decimals
- **WHEN** the user evaluates `0.1+0.2`
- **THEN** the result is `0.3`

#### Scenario: Dividing and multiplying back
- **WHEN** the user evaluates `1÷3×3`
- **THEN** the result is `1`

### Requirement: Result format
Results SHALL be shown without an exponent or unnecessary trailing zeros. Results with a fractional part SHALL be rounded half up to 15 significant digits, but digits before the decimal point SHALL never be rounded away.

#### Scenario: Repeating decimal
- **WHEN** the user evaluates `2÷3`
- **THEN** the result is `0.666666666666667`

#### Scenario: Trailing zeros
- **WHEN** the user evaluates `1.50+1.50`
- **THEN** the result is `3`

#### Scenario: Large whole number
- **WHEN** the user evaluates `999999999×999999999`
- **THEN** the result is shown as `999,999,998,000,000,001`

#### Scenario: Long result on screen
- **WHEN** a result is wider than the display
- **THEN** the user can scroll horizontally to read all of it

### Requirement: Division by zero
The system SHALL report division by zero with a specific message and keep the expression.

#### Scenario: Dividing by zero
- **WHEN** the user evaluates `8÷0`
- **THEN** a message says that dividing by zero is not possible and the expression remains `8÷0`

### Requirement: Incomplete expression
The system SHALL report an expression that ends in an operator or a negative sign as incomplete and keep the expression.

#### Scenario: Trailing operator
- **WHEN** the user evaluates `5+`
- **THEN** a message says that the expression is incomplete and the expression remains `5+`

### Requirement: Result too large
The system SHALL report a result whose absolute value is 10^30 or more as too large and keep the expression.

#### Scenario: Exceeding the limit
- **WHEN** the user evaluates `1000000000000000×1000000000000000`
- **THEN** a message says that the result is too large and the expression is kept

### Requirement: Evaluating an empty expression
Pressing `=` on an empty expression SHALL do nothing.

#### Scenario: Equals with no input
- **WHEN** the expression is empty and the user presses `=`
- **THEN** the display stays empty and no message is shown
