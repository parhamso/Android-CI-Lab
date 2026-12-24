# Spec Delta

## Purpose

Defines how benchmark results are turned into a report that others can check, reproduce and use to judge whether ApkSim is worth adopting.

## ADDED Requirements

### Requirement: Generated report
The benchmark SHALL generate a Markdown report entirely from raw result files, and SHALL publish both together.

#### Scenario: Regenerating the report
- **WHEN** someone runs the report command on the same raw results
- **THEN** it produces the same report

### Requirement: Origin of results
The report SHALL link to the GitHub Actions run and the commit that produced its results. A report on results that GitHub did not produce SHALL say so.

#### Scenario: Checking where results came from
- **WHEN** a reader opens a report made by the benchmark workflow
- **THEN** they can follow a link to the workflow run and to the exact code it used

#### Scenario: Local results
- **WHEN** a report is made from results collected on a developer's machine
- **THEN** it says that they were not produced by GitHub Actions

### Requirement: Performance summary
For each configuration and measurement, the report SHALL show the median, the spread and the number of valid runs. Differences from the emulator SHALL include a 95% confidence interval.

#### Scenario: Clear difference
- **WHEN** the confidence interval for a difference excludes zero
- **THEN** the report states which configuration is better and by how much

#### Scenario: Unclear difference
- **WHEN** the confidence interval includes zero
- **THEN** the report says no clear difference was found

### Requirement: Like-for-like comparisons
The report SHALL compare cold runs with cold runs and warm runs with warm runs.

#### Scenario: Warm ApkSim
- **WHEN** the report compares warm ApkSim runs with the emulator
- **THEN** it uses the emulator's warm runs, not its cold runs

### Requirement: Bottlenecks
The report SHALL show how each configuration's time is divided between phases and name the longest one.

#### Scenario: Phase breakdown
- **WHEN** a reader opens the report
- **THEN** they can see each phase's share of the time for every configuration

### Requirement: Adoption verdict
The report SHALL give separate cold and warm verdicts on whether ApkSim reduced time and reduced resource use, and one verdict on reliability.

It SHALL report a reliability loss if a test disagrees, is missing only on ApkSim, is flaky only on ApkSim or counts against ApkSim under the emulator flakiness rule, or if a defect counts as a loss. Otherwise it SHALL say "no reliability loss found", with the number of valid runs and defects behind it and the failure rate that could have gone unnoticed.

#### Scenario: Faster but less reliable
- **WHEN** ApkSim is faster but misses a defect the emulator detects
- **THEN** the report states the time reduction and says a reliability loss was found

#### Scenario: Mixed cold and warm results
- **WHEN** ApkSim is faster in cold runs and slower in warm runs
- **THEN** the report states both results and does not combine them into one time verdict

#### Scenario: No loss found
- **WHEN** every reliability check passes with enough data
- **THEN** the report says no reliability loss was found, without claiming that ApkSim is as reliable as the emulator

### Requirement: Minimum data
A time or resource verdict SHALL require at least 8 valid runs in each of the two configurations it compares. "No reliability loss found" SHALL require at least 8 valid runs in all four configurations and no inconclusive defect result on either device. Without them, the report SHALL say "not enough data". A reliability loss that was found SHALL be reported regardless.

#### Scenario: Too few warm runs
- **WHEN** only 2 of 10 warm ApkSim runs are valid
- **THEN** the warm verdicts say "not enough data", and the cold verdicts are still given if they have enough runs

### Requirement: Disclosure
The report SHALL list failed and invalid runs, and the known limits of the comparison, including the small app, ApkSim's simulated clock, the untested release build and the features this app does not exercise.

#### Scenario: Invalid runs
- **WHEN** any run was invalid or failed
- **THEN** the report shows how many and why
