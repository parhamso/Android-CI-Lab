# app-theme Specification

## Purpose

Defines how the app's appearance follows the device's light or dark setting so that it stays readable and consistent with the rest of the system.

## Requirements

### Requirement: Follow the system theme
The system SHALL use a light appearance when the device is in light mode and a dark appearance when the device is in dark mode, across the calculator, history and dialogs.

#### Scenario: Dark mode
- **WHEN** the device is in dark mode and the user opens the app
- **THEN** the calculator and history use dark backgrounds with readable light text

#### Scenario: Light mode
- **WHEN** the device is in light mode and the user opens the app
- **THEN** the calculator and history use light backgrounds with readable dark text

#### Scenario: Changing the setting while the app is open
- **WHEN** the device switches between light and dark mode while an expression is entered
- **THEN** the appearance changes and the expression is kept
