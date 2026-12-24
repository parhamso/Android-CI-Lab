# CI benchmark: ApkSim against the Android Emulator

This benchmark runs the app's 12 instrumented tests on [ApkSim](https://github.com/aglose/apksim) and on the Android Emulator, and reports whether ApkSim saves time and resources without missing problems that the emulator finds.

## Run it on GitHub

Start the **Benchmark** workflow by hand, from the Actions tab or with:

```sh
gh workflow run benchmark.yml              # 10 rounds
gh workflow run benchmark.yml -f rounds=1  # a trial, which always reports "not enough data"
```

Each round runs four configurations, every one on its own runner:

| | Cold | Warm |
|---|---|---|
| Emulator | Downloads everything and boots | Restores a cache and starts from a snapshot |
| ApkSim | Pulls the image, with no translated classes | Restores the image and classes translated from another build |

Another job tries three builds with a known defect on both devices. The report is on the workflow run's page, and the `benchmark-results` artifact has it together with the raw results. To publish them, unpack the artifact into a new folder under `results/` and commit it.

The **Smoke check** workflow is separate. It runs on every push to `main` and every pull request, with the unit tests and one run of the instrumented tests on ApkSim.

## Read the results

- `report.md` starts with the verdict. Time, memory and CPU have separate answers for cold and warm runs, and need 8 valid runs of each configuration.
- "No reliability loss found" is not proof that ApkSim is as reliable. The report says how often a test could fail without being noticed.
- `runs/` has one file per timed run, and `defects/` one per run of a defect build. Every number in the report comes from these files.
- `null` in a file means that something could not be recorded. "not applicable" means that the configuration has no such thing: ApkSim installs the app as part of starting.
- A run is `invalid` if its conditions were not met, such as a snapshot that did not load, and `failed` if it broke. Neither counts, and the report lists both. A failing test does not make a run invalid.

The rules are in [the specs](../openspec/) and the versions of all tools in [`versions.env`](versions.env).

## Run it locally

You need Python 3, Docker and the Android SDK, with `ANDROID_HOME` set. Run these from the project's folder.

Run the smoke check, the tests of the benchmark itself, and the check of the pinned versions:

```sh
benchmark/smoke.sh
for folder in lib defects report; do (cd benchmark/$folder && python3 -m unittest); done
python3 benchmark/lib/versions.py
```

Build the app and the defects into a new folder, then time ApkSim cold and warm:

```sh
work=$(mktemp -d)
benchmark/build.sh "$work/builds"

python3 benchmark/lib/run.py begin "$work/runs/apksim-cold" --device apksim --cache cold --round 1 --builds "$work/builds"
benchmark/devices/apksim.sh "$work/builds/working" "$work/runs/apksim-cold"

benchmark/devices/apksim.sh --prepare "$work/builds/history-oldest-first" "$work/cache"
python3 benchmark/lib/run.py begin "$work/runs/apksim-warm" --device apksim --cache warm --round 1 --builds "$work/builds"
benchmark/devices/apksim.sh "$work/builds/working" "$work/runs/apksim-warm" "$work/cache"
```

For the emulator, start one with an API 37 `google_atd` image yourself, and give its serial number. Setup and device start are not measured this way:

```sh
export ANDROID_SERIAL=emulator-5554
python3 benchmark/lib/run.py begin "$work/runs/emulator-cold" --device emulator --cache cold --round 1 --builds "$work/builds"
python3 benchmark/lib/run.py mark "$work/runs/emulator-cold" setup
benchmark/devices/emulator.sh "$work/builds/working" "$work/runs/emulator-cold"
```

Try the defects on both devices, then write the report:

```sh
python3 benchmark/defects/detect.py "$work/builds" "$work/runs/defects"
python3 benchmark/report/collect.py "$work/builds" 1 "$work/runs" "$work/results"
python3 benchmark/report/report.py "$work/results"
```

Local runs are for testing the scripts. They are usually marked invalid, because memory and CPU can only be measured on Linux, and a cold ApkSim run needs a machine that does not have the image yet.
