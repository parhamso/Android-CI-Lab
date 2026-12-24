# Spec Delta

## Purpose

Defines how the benchmark checks that a faster CI configuration still gives trustworthy results, by comparing outcomes, flakiness and defect detection.

## ADDED Requirements

### Requirement: Per-test agreement
The benchmark SHALL compare the outcome of every instrumented test on ApkSim with its outcome on the emulator, including tests that are missing or skipped. Cold runs SHALL be compared with cold runs and warm runs with warm runs. A test disagrees when it always passes on one device and always fails on the other.

#### Scenario: Different outcome
- **WHEN** a test passes in every emulator run and fails in every ApkSim run
- **THEN** the disagreement is reported with the test's name

#### Scenario: Missing test
- **WHEN** a test runs on the emulator but is absent or skipped on ApkSim
- **THEN** it is reported as missing, not as passed

### Requirement: Flakiness
Tests SHALL run without automatic retries. Any test with both passes and failures in the same configuration SHALL be reported as flaky.

Tests that are flaky on the emulator SHALL be reported separately, with their failure rates on both devices. They SHALL count against ApkSim only if they fail significantly more often there than in the matching emulator configuration (one-sided Fisher's exact test, 5% level).

#### Scenario: Intermittent failure
- **WHEN** a test fails in 1 of 10 rounds of a configuration
- **THEN** it is reported as flaky with a rate of 1 in 10

#### Scenario: Flaky only on the emulator
- **WHEN** a test fails once on the emulator and always passes on ApkSim
- **THEN** it is listed as flaky on the emulator and is not a reliability loss for ApkSim

#### Scenario: Flaky on the emulator but failing far more on ApkSim
- **WHEN** a test fails in 1 of 10 emulator runs and 9 of 10 ApkSim runs
- **THEN** it counts as a reliability loss for ApkSim

### Requirement: Seeded defects
The benchmark SHALL test 3 defective builds, each with one known defect. A defect counts as detected only when a test that passes on the unmodified build fails on the defective one.

#### Scenario: Defect detected
- **WHEN** a test that passes on the unmodified build fails on a defective build
- **THEN** the defect is recorded as detected by that configuration, with the test's name

#### Scenario: Infrastructure failure
- **WHEN** a defective build's run fails before its tests start
- **THEN** that run is inconclusive, not detected

### Requirement: Repeated defect runs
Each defective build SHALL run once on each device. If either run misses the defect or is inconclusive, the build SHALL run twice more on both devices. Leaving out inconclusive runs, each device's result SHALL be "detected" if every run caught the defect, "missed" if none did, "inconsistent" if only some did, and "inconclusive" if no runs remain.

#### Scenario: Repeating a missed defect
- **WHEN** ApkSim misses a defect in its first run
- **THEN** that build runs twice more on both ApkSim and the emulator

### Requirement: Defect detection losses
A missed or inconsistent result on ApkSim SHALL count as a reliability loss when the emulator's result is "detected". Defects the emulator does not detect SHALL be listed and SHALL NOT be used as evidence of reliability.

#### Scenario: Inconsistent detection
- **WHEN** ApkSim catches a defect in 1 of 3 runs and the emulator catches it in all 3
- **THEN** ApkSim's result is "inconsistent" and counts as a reliability loss

### Requirement: Separate from timing
Defective builds SHALL NOT contribute to performance results, and seeded defects SHALL NOT be present in the app's source or default builds.

#### Scenario: Default build
- **WHEN** the app is built without choosing a defect
- **THEN** the build contains no seeded defect
