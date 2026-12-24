# Tasks

Groups 1 to 6 are built and checked on a developer's machine. Groups 7 and 8 need GitHub and start only when the owner asks for a push.

## 1. Builds

- [x] 1.1 Update Espresso to 3.7.0 and AndroidX JUnit to 1.3.0; verify the unit tests pass and all 12 instrumented tests pass on an Android 37 emulator and on ApkSim
- [x] 1.2 Add `benchmark/versions.env` with exact versions, digests and checksums for everything except the emulator program; verify a script can look up or download each item and confirm its version, digest or checksum
- [x] 1.3 Add the 3 defect patches; verify each applies cleanly and makes only its expected test in design.md fail, on both a local emulator and ApkSim
- [x] 1.4 Add a build script that builds the working app and the 3 defect builds, times each build and writes APK checksums; verify changing one byte of an APK makes the checksum check fail

## 2. Measurement

- [x] 2.1 Define the raw result format, including run status, environment, "not applicable" phases and the start and end of the total job time; verify a validation test accepts a complete example and rejects one with a missing field
- [x] 2.2 Add the phase timer and a resource sampler that reads 10 times per second; verify in a Linux container that a 1.5-second process with known duration, CPU use and a 0.3-second memory peak is measured within 15%

## 3. Device scripts

- [x] 3.1 Add `emulator.sh`, which installs the app, runs the tests on a running emulator and converts the output to the result format; verify on a local Android 37 emulator that it records 12 passing tests and separate installation and test times, and that a failing test is recorded as failed
- [x] 3.2 Add the snapshot check; verify locally that a warm start with its snapshot is valid and one with the snapshot deleted is marked invalid
- [x] 3.3 Add `apksim.sh` with cold and warm modes; verify with the Linux image that both record 12 passing tests, that the warm run uses a class cache filled from a defect build, and that a missing cache is marked invalid
- [x] 3.4 After the job total is recorded, run the 12 tests twice more on ApkSim, once normally and once with `--realtime-clock`, alternating the order by round; verify both durations are stored separately, the order changes between rounds and the total does not change

## 4. Defect detection

- [x] 4.1 Add the detection script; verify with tests that it separates detected, missed, inconsistent and inconclusive results, and requests two more runs on both devices when either one misses a defect or is inconclusive
- [x] 4.2 Run all 3 defects through the detection script on a local emulator and ApkSim; verify each result names the expected test

## 5. Report

- [x] 5.1 Add the statistics and per-test comparison; verify unit tests cover medians, confidence intervals, disagreement, absent and skipped tests, the clock comparison, and flakiness, including 1 of 10 emulator failures against 5, 6 and 9 of 10 on ApkSim
- [x] 5.2 Generate the report with the verdict, bottlenecks, failures and limitations; verify tests on sample results cover "faster but less reliable", "no reliability loss found" with its limit, "no clear difference", different cold and warm results, "not enough data", a test that is flaky only on the emulator, an inconsistent defect, a defect the emulator misses, invalid runs and mixed emulator versions, and that two runs give identical output
- [x] 5.3 Run 1 local round of all four configurations through the scripts and the report; verify the report is complete and says "not enough data"

## 6. Workflows and documentation

- [x] 6.1 Add `smoke.yml`; verify it passes a workflow linter, uses no secrets, and its commands pass locally and fail when a test is broken in a temporary copy
- [x] 6.2 Add `benchmark.yml` with a manual trigger, a round count that defaults to 10, enabling KVM, `android-emulator-runner` with phase timing, and the prepare, benchmark, defect and report jobs; verify it passes a workflow linter and every action is pinned to a commit
- [x] 6.3 Document how to run the benchmark and read its results in `benchmark/README.md`; verify its local commands work as written
- [x] 6.4 Link the report to the GitHub run and commit that produced it; verify with tests that a GitHub result has both links and a local result says that it was not made by GitHub
- [x] 6.5 Run the benchmark's own tests in the smoke check; verify the check fails when one of them is broken in a temporary copy
- [x] 6.6 Add a main `README.md` that explains the project, its current result, how to check it and how to run it again; verify its links and commands work

## 7. First run on GitHub

- [x] 7.1 When the owner asks, create the public GitHub repository and push `main`; verify the repository page shows the latest commit and `smoke.yml` passes
- [ ] 7.2 Run `benchmark.yml` with 1 round; verify all four configurations record 12 tests, the emulator uses KVM, setup and device start are timed separately, the warm emulator loads its snapshot and the caches fit GitHub's limit; stop and revisit the plan if a device cannot run the tests
- [ ] 7.3 Break a test on a trial branch; verify `smoke.yml` fails there

## 8. Full benchmark

- [ ] 8.1 Run the full 10-round benchmark; verify every configuration has 10 recorded runs, with any invalid ones explained
- [ ] 8.2 Publish the raw results and report under `benchmark/results/` and put the result in the main `README.md`; verify regenerating the report from the published files gives the same output
- [ ] 8.3 Check every claim in the report's verdict against the raw results; verify each has a matching figure
