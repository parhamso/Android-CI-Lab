# Spec Delta

## Purpose

Defines which CI configurations the benchmark compares, how their runs are kept comparable and repeatable, and which measurements each run produces.

## ADDED Requirements

### Requirement: Configurations
The benchmark SHALL run the existing instrumented tests in four configurations: emulator cold, emulator warm, ApkSim cold and ApkSim warm. Cold runs SHALL start without benchmark caches, and warm runs SHALL start with them restored. Warm caches SHALL NOT be filled using the measured build of the app, because real caches come from an earlier build.

#### Scenario: Full benchmark
- **WHEN** a full benchmark completes
- **THEN** results exist for all four configurations

#### Scenario: Filling the warm cache
- **WHEN** an app is run to fill a warm cache
- **THEN** its APK has a different checksum from the measured one

#### Scenario: Missing warm cache
- **WHEN** a warm run cannot restore its cache
- **THEN** the run is marked invalid and is not counted as a warm result

#### Scenario: Snapshot does not load
- **WHEN** a warm emulator run cold boots because its snapshot did not load
- **THEN** the run is marked invalid, even though its tests ran

### Requirement: Identical inputs
All measured runs of one benchmark SHALL use APKs from a single build, the same runner type and the same Android API level.

#### Scenario: APK mismatch
- **WHEN** an APK's checksum differs from the one recorded by the build
- **THEN** the run fails before any test starts

### Requirement: Pinned tools
Every tool, system image and third-party workflow action SHALL be pinned to an exact version, except the emulator program, which SHALL be the latest stable version. Each result SHALL record the versions used, and all emulator runs of one benchmark SHALL use the same emulator version.

#### Scenario: Inspecting a result
- **WHEN** someone opens a raw result
- **THEN** it shows the commit, tool versions, API level, runner image and CPU model

#### Scenario: Emulator version changes
- **WHEN** the emulator runs of one benchmark used different emulator versions
- **THEN** the benchmark is marked invalid, and the report lists the versions and gives no verdict

### Requirement: Repeated runs
A full benchmark SHALL run each configuration in 10 rounds by default. Every run SHALL use a fresh runner, and each round SHALL include every configuration.

#### Scenario: Default round count
- **WHEN** a full benchmark is started without choosing a round count
- **THEN** each configuration is run 10 times

#### Scenario: Failed run
- **WHEN** a run fails
- **THEN** its failure and available measurements are kept, and it is not silently replaced by another run

### Requirement: Measurements
Each run SHALL record the duration of setup, device start, app installation and tests, plus total job time, peak memory, CPU time and downloaded bytes. Memory and CPU SHALL be measured the same way in every configuration, and memory SHALL be sampled at least 10 times per second.

#### Scenario: Phase does not apply
- **WHEN** a configuration has no separate phase, such as app installation
- **THEN** that phase is recorded as not applicable instead of zero

### Requirement: Total job time
Total job time SHALL start before the first device-specific step, including enabling KVM and restoring caches, and SHALL stop when the test results are saved. Device shutdown and later runs SHALL NOT count.

#### Scenario: Device shutdown
- **WHEN** the emulator shuts down after its test results are saved
- **THEN** the shutdown does not change the total job time

### Requirement: Valid runs
A run SHALL count as valid only when all its measurements and test results were recorded and its configuration's caches were in the required state. A failed test SHALL NOT make a run invalid.

#### Scenario: Test failure in a complete run
- **WHEN** a test fails but the run records all its measurements and results
- **THEN** the run is valid and the failure counts towards reliability

### Requirement: Clock comparison
After the total job time is recorded, each ApkSim job SHALL run the tests once with the simulated clock and once with the real-time clock. The order SHALL alternate between rounds. The effect of the simulated clock SHALL be calculated only from these two runs, and neither SHALL contribute to other performance or reliability results.

#### Scenario: Comparing clocks
- **WHEN** the effect of the simulated clock is calculated
- **THEN** the timed run is not used, because it may have started without translated classes

### Requirement: Triggers
The full benchmark SHALL start only when someone starts it manually. Pushes to the main branch and pull requests SHALL run a smoke check with the unit tests, the benchmark's own tests and one run of the existing instrumented tests on ApkSim.

#### Scenario: Push to main
- **WHEN** a commit is pushed to the main branch
- **THEN** the smoke check runs and the full benchmark does not
