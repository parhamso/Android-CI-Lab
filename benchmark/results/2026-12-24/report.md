# ApkSim against the Android Emulator

This report compares running the app's instrumented tests on ApkSim and on the Android Emulator, over 10 rounds of four configurations. Cold runs start without caches and warm runs restore them. It is generated from the raw results next to it.

The results come from [this GitHub Actions run](https://github.com/parhamso/Android-CI-Lab/actions/runs/51613867250/attempts/1), which tested commit [`445fb81`](https://github.com/parhamso/Android-CI-Lab/tree/445fb81ed358f886a3a78d15f506122815de80b3).

## Verdict

| Question | Cold | Warm |
| --- | --- | --- |
| Did ApkSim reduce time? | **Reduced.** ApkSim is better: 63.5 s less (76%), 95% CI 58.0 s to 71.6 s | **Reduced.** ApkSim is better: 46.3 s less (65%), 95% CI 36.0 s to 51.7 s |
| Did ApkSim reduce memory use? | **Reduced.** ApkSim is better: 3,824 MB less (92%), 95% CI 3,807 MB to 3,870 MB | **Reduced.** ApkSim is better: 3,693 MB less (91%), 95% CI 3,681 MB to 3,715 MB |
| Did ApkSim reduce CPU use? | **Reduced.** ApkSim is better: 141.5 s less (88%), 95% CI 129.8 s to 177.2 s | **Reduced.** ApkSim is better: 80.9 s less (77%), 95% CI 70.0 s to 114.7 s |

**Reliability: no reliability loss found, based on at least 10 valid runs of each configuration and 3 defects that the emulator detects. A test that fails up to 26% of the time on ApkSim could still have gone unnoticed, so this does not show that ApkSim is as reliable as the emulator.**

## Performance

Each cell shows the median and, in brackets, the middle half of the valid runs. Differences are between medians, with a bootstrap 95% confidence interval (CI).

### Cold

| Measurement | Emulator (10 valid runs) | ApkSim (10 valid runs) | ApkSim against the emulator |
| --- | --- | --- | --- |
| Total job time | 83.0 s (78.7 s to 87.2 s) | 19.5 s (18.3 s to 20.6 s) | ApkSim is better: 63.5 s less (76%), 95% CI 58.0 s to 71.6 s |
| Setup | 42.3 s (39.4 s to 45.1 s) | 15.2 s (12.8 s to 16.1 s) | ApkSim is better: 27.1 s less (64%), 95% CI 23.3 s to 32.2 s |
| Device start | 22.9 s (22.7 s to 26.4 s) | 0.8 s (0.7 s to 1.1 s) | ApkSim is better: 22.1 s less (97%), 95% CI 20.9 s to 26.2 s |
| App installation | 0.8 s (0.7 s to 0.9 s) | Not applicable | Not applicable |
| Tests | 15.9 s (15.4 s to 17.8 s) | 3.7 s (3.3 s to 4.6 s) | ApkSim is better: 12.1 s less (77%), 95% CI 10.9 s to 14.4 s |
| Peak memory | 4,160 MB (4,147 MB to 4,180 MB) | 337 MB (321 MB to 342 MB) | ApkSim is better: 3,824 MB less (92%), 95% CI 3,807 MB to 3,870 MB |
| CPU time | 161.1 s (155.2 s to 190.3 s) | 19.6 s (17.8 s to 23.8 s) | ApkSim is better: 141.5 s less (88%), 95% CI 129.8 s to 177.2 s |
| Downloaded | 1,310 MB (1,309 MB to 1,338 MB) | 591 MB (591 MB to 593 MB) | ApkSim is better: 719 MB less (55%), 95% CI 712 MB to 755 MB |

### Warm

| Measurement | Emulator (10 valid runs) | ApkSim (10 valid runs) | ApkSim against the emulator |
| --- | --- | --- | --- |
| Total job time | 71.4 s (65.4 s to 73.9 s) | 25.0 s (21.7 s to 30.9 s) | ApkSim is better: 46.3 s less (65%), 95% CI 36.0 s to 51.7 s |
| Setup | 47.3 s (44.0 s to 52.8 s) | 19.0 s (17.3 s to 27.1 s) | ApkSim is better: 28.2 s less (60%), 95% CI 17.9 s to 35.1 s |
| Device start | 4.7 s (4.6 s to 4.7 s) | 0.6 s (0.6 s to 0.7 s) | ApkSim is better: 4.0 s less (86%), 95% CI 4.0 s to 5.1 s |
| App installation | 0.8 s (0.6 s to 1.1 s) | Not applicable | Not applicable |
| Tests | 15.4 s (14.8 s to 18.3 s) | 3.3 s (2.9 s to 3.5 s) | ApkSim is better: 12.1 s less (79%), 95% CI 11.3 s to 15.7 s |
| Peak memory | 4,065 MB (4,060 MB to 4,078 MB) | 372 MB (367 MB to 379 MB) | ApkSim is better: 3,693 MB less (91%), 95% CI 3,681 MB to 3,715 MB |
| CPU time | 105.3 s (97.2 s to 130.0 s) | 24.4 s (19.4 s to 25.3 s) | ApkSim is better: 80.9 s less (77%), 95% CI 70.0 s to 114.7 s |
| Downloaded | 2,475 MB (2,433 MB to 2,516 MB) | 576 MB (576 MB to 591 MB) | ApkSim is better: 1,899 MB less (77%), 95% CI 1,847 MB to 1,940 MB |

Memory, CPU time and downloads cover the whole machine, above its level just before setup. Downloads include restored caches.

## Bottlenecks

| Configuration | Setup | Device start | App installation | Tests | Longest phase |
| --- | --- | --- | --- | --- | --- |
| Emulator, cold | 42.3 s (52%) | 22.9 s (28%) | 0.8 s (1%) | 15.9 s (19%) | Setup |
| ApkSim, cold | 15.2 s (77%) | 0.8 s (4%) | Not applicable | 3.7 s (19%) | Setup |
| Emulator, warm | 47.3 s (69%) | 4.7 s (7%) | 0.8 s (1%) | 15.4 s (23%) | Setup |
| ApkSim, warm | 19.0 s (83%) | 0.6 s (3%) | Not applicable | 3.3 s (14%) | Setup |

## Simulated clock

After each timed ApkSim run, the tests ran twice more: once with the simulated clock and once with the real one. These runs count towards nothing else.

| Job | Pairs | Simulated clock | Real clock | Median saving |
| --- | --- | --- | --- | --- |
| Cold | 10 | 2.8 s | 6.8 s | 4.0 s |
| Warm | 10 | 3.5 s | 7.3 s | 3.8 s |

## Reliability

| Configuration | Valid runs | Tests per run | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- | --- |
| Emulator, cold | 10 | 12 | 120 | 0 | 0 |
| ApkSim, cold | 10 | 12 | 120 | 0 | 0 |
| Emulator, warm | 10 | 12 | 120 | 0 | 0 |
| ApkSim, warm | 10 | 12 | 120 | 0 | 0 |

**Counts against ApkSim:** nothing.

**Other observations:** none.

### Seeded defects

| Defect | Emulator | ApkSim |
| --- | --- | --- |
| History is listed oldest first | Detected: 1 of 1 run by `HistorySheetTest#historyIsNewestFirstAndGrouped` | Detected: 1 of 1 run by `HistorySheetTest#historyIsNewestFirstAndGrouped` |
| Cancelling "Clear history" clears it anyway | Detected: 1 of 1 run by `HistorySheetTest#keepsHistoryAfterCancelling` | Detected: 1 of 1 run by `HistorySheetTest#keepsHistoryAfterCancelling` |
| Input is lost when the screen is recreated | Detected: 1 of 1 run by `MainActivityTest#inputSurvivesRecreation` | Detected: 1 of 1 run by `MainActivityTest#inputSurvivesRecreation` |

## Failed and invalid runs

40 of 40 timed runs were valid. No defect run failed.

## Limitations

- **One small app.** The results come from 12 tests that take seconds. A larger test suite spends relatively less time on setup and device start, so the gain could be quite different.
- **Simulated clock.** ApkSim skips idle time by default, which can hide timing bugs that would show on a device.
- **Debug build only.** The optimized release build is not tested, so problems caused by optimization go unseen.
- **Features this app does not use.** It has one screen, a local database and dialogs. Nothing here says how ApkSim handles networking, permissions, notifications, background work, the camera, web views, native code or moving between apps.
- **One Android version.** Both devices run API level 37, the only one that ApkSim offers.
- **Three defects.** They were chosen by the benchmark's author. Catching them is evidence for these defects only.
- **Where device start ends.** ApkSim loads the app as part of starting, so its device start includes what the emulator does during installation and at the beginning of its tests. The total is not affected.
- **Shared runners.** GitHub's machines differ from job to job. The spread of the results shows how much that matters.
- **The emulator program is not pinned.** It is the latest stable version, so a later benchmark may use another one.

## Environment

- **Commit:** `445fb81ed358f886a3a78d15f506122815de80b3`
- **Runner image:** ubuntu24 20261129.29.1 (48 runs)
- **Processor:** AMD EPYC 7763 64-Core Processor (9 runs); AMD EPYC 9V45 96-Core Processor (7 runs); AMD EPYC 9V74 80-Core Processor (12 runs); INTEL(R) XEON(R) PLATINUM 8573C (8 runs); Intel(R) Xeon(R) 6973P-C (1 run); Intel(R) Xeon(R) 6975P-C (10 runs); Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz (1 run)
- **CPUs:** 4 (48 runs)
- **Acceleration:** KVM
- **ApkSim:** 0.104.0 (sha256:f130dfb897398231509a2eff8755ec9fb60ba3500c3db1b468f80ab8d4767bb2)
- **Docker:** 28.0.4
- **Emulator:** 37.3.10 (16970787)
- **Emulator action:** v2.38.0 a421e43855164a8197daf9d8d40fe71c6996bb0d
- **Platform tools:** 37.0.3
- **Sdk tools:** 20.0
- **System image:** google_atd x86_64 revision 7
- **Build time:** `working` 109.3 s; `cancel-clears-history` 7.0 s; `history-oldest-first` 5.6 s; `input-lost-on-recreation` 5.6 s. Builds after the first reuse its work, and none count towards job times
