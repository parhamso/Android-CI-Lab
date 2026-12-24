# Android CI Lab

Can [ApkSim](https://github.com/aglose/apksim) replace the Android Emulator for UI tests in CI? This project measures it on GitHub Actions, using a small calculator app with 12 instrumented tests.

The benchmark compares time, memory, CPU use and downloads, with cold and warm caches. It also checks whether ApkSim gives the same test results as the emulator, and whether it catches three known defects.

## Result

**For this small app, yes, as far as these tests can show.** ApkSim 0.104.0 was faster and used much less memory and CPU. It passed the same 12 tests in all 20 runs, and caught the same three defects as the emulator.

| Median of 10 runs | Emulator | ApkSim | Difference |
| --- | --- | --- | --- |
| Total time, cold | 83.0 s | 19.5 s | 76% less |
| Total time, warm | 71.4 s | 25.0 s | 65% less |
| Peak memory, cold | 4,160 MB | 337 MB | 92% less |
| Peak memory, warm | 4,065 MB | 372 MB | 91% less |
| CPU time, cold | 161.1 s | 19.6 s | 88% less |
| CPU time, warm | 105.3 s | 24.4 s | 77% less |

Before relying on this:

- It does not show that ApkSim is as reliable as the emulator. A test that fails up to 26% of the time on ApkSim could have gone unnoticed.
- It is one small app with 12 short tests, so a larger project could see a different gain.
- The emulator gives its Android 37 device 4 GB of memory by default, which explains most of its memory use.
- Restoring ApkSim from GitHub's cache did not make it faster than downloading it.

The [full report](benchmark/results/2026-12-24/report.md) has the details and all limitations. It comes from [this GitHub Actions run](https://github.com/parhamso/Android-CI-Lab/actions/runs/51613867250).

## Check a result yourself

- Every published report links to the GitHub Actions run and the exact code that produced it.
- The raw results are published next to the report. This command writes the report again from them, and `git diff` then shows whether anything changed:

  ```sh
  python3 benchmark/report/report.py benchmark/results/2026-12-24
  ```

- The rules for the verdict were [written down](openspec/changes/add-ci-benchmark/specs/) before there were any results.
- The report lists failed and invalid runs, and the limits of the comparison.

## Run the benchmark again

1. Fork this repository and enable workflows in the fork's **Actions** tab.
2. Open the **Benchmark** workflow and choose **Run workflow**. It needs no secrets.
3. Read the report on the run's page when it finishes.

Expect similar conclusions, not identical numbers: GitHub's machines vary, and the emulator is always the latest stable version. All other tools are pinned in [`versions.env`](benchmark/versions.env). If Google replaces a pinned Android package, the workflow stops and says which version to update.

[The benchmark's README](benchmark/README.md) explains the results in more detail and how to run the parts locally.
