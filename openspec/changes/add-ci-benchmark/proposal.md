# Proposal

## Why

Android UI tests in CI usually run on an emulator, which is slow to start and uses a lot of memory. ApkSim claims to run the same tests without one, but there is no independent evidence of what it would do for this project. This change builds a repeatable benchmark on GitHub Actions to find out.

## What Changes

- Run the existing 12 instrumented tests on the Android Emulator and on ApkSim, each with cold and warm caches, for 10 rounds.
- Record time per phase, total job time, memory, CPU time and download size for every run.
- Check reliability by comparing results test by test, measuring flakiness without retries, and seeding 3 known defects.
- Generate a Markdown report from the raw results, including failures and limitations.
- Add a small smoke check on pushes and pull requests, and a manual trigger for the full benchmark.
- Publish the project as a public GitHub repository, with a main README, so that others can check the result and run the benchmark again.

Out of scope: testing the optimized release build, other simulators (including Google's `android apksim`), physical devices, macOS or larger runners, parallel sharding, and changes to the calculator's behavior.

## Capabilities

### New Capabilities

- `benchmark-runs`: Which configurations are run, how runs are kept comparable, and what is measured.
- `benchmark-reliability`: How agreement, flakiness and defect detection are assessed.
- `benchmark-report`: How raw results become a report, and what it must disclose.

### Modified Capabilities

None.

## Impact

- **Code:** adds a `benchmark/` directory and GitHub Actions workflows. The app's source does not change; seeded defects are patches applied only in benchmark builds.
- **Build:** updates two test libraries, Espresso to 3.7.0 and AndroidX JUnit to 1.3.0. With the current versions, all 12 instrumented tests fail on Android 37.
- **Dependencies:** ApkSim, the `android-emulator-runner` action and Android emulator packages, used only in CI. All are pinned except the emulator program, whose version is recorded.
- **Visibility:** the source and full commit history become public.
