# Android CI Lab

Can [ApkSim](https://github.com/aglose/apksim) replace the Android Emulator for UI tests in CI? This project measures it on GitHub Actions, using a small calculator app with 12 instrumented tests.

The benchmark compares time, memory, CPU use and downloads, with cold and warm caches. It also checks whether ApkSim gives the same test results as the emulator, and whether it catches three known defects.

## Result

There is no result yet. The full benchmark has not been run, and its report will be linked here.

## Check a result yourself

- Every published report links to the GitHub Actions run and the exact code that produced it.
- The raw results are published next to the report. This command writes the report again from them, and `git diff` then shows whether anything changed:

  ```sh
  python3 benchmark/report/report.py benchmark/results/NAME
  ```

- The rules for the verdict were [written down](openspec/changes/add-ci-benchmark/specs/) before there were any results.
- The report lists failed and invalid runs, and the limits of the comparison.

## Run the benchmark again

1. Fork this repository and enable workflows in the fork's **Actions** tab.
2. Open the **Benchmark** workflow and choose **Run workflow**. It needs no secrets.
3. Read the report on the run's page when it finishes.

Expect similar conclusions, not identical numbers: GitHub's machines vary, and the emulator is always the latest stable version. All other tools are pinned in [`versions.env`](benchmark/versions.env). If Google replaces a pinned Android package, the workflow stops and says which version to update.

[The benchmark's README](benchmark/README.md) explains the results in more detail and how to run the parts locally.
