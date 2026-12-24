# Design

## Context

See proposal.md for motivation. The project is a single `app` module (minSdk 25, targetSdk 37) with 12 instrumented tests in three classes. It has no CI. The instrumented tests run against the debug build.

Facts from the tools' documentation, checked on 2026-12-23:

- ApkSim's Linux image runs without KVM, and always runs Android 17 (API 37).
- ApkSim runs tests in one process on a simulated clock that skips idle time. `--realtime-clock` turns that off.
- Google's Android CLI has an unrelated simulator whose command is also `apksim`. This design uses the open-source `aglose/apksim`.
- Standard Linux runners for public repositories have 4 CPUs and 16 GB of memory.

### Local trial

On 2026-12-24 the plan was tried on an Apple Silicon Mac in temporary copies of the project, using an Android 37 ATD emulator (4 CPUs) and ApkSim's Linux image (4 CPUs):

- With the current test libraries, all 12 tests fail on both devices: Espresso 3.5.1 calls `InputManager.getInstance()`, which Android 37 no longer has. With Espresso 3.7.0 and AndroidX JUnit 1.3.0, all 12 pass on both.
- 10 rounds of all four configurations gave 40 runs with 12 of 12 tests passing. Median totals were 21.5 s (emulator cold), 14.6 s (emulator warm), 2.6 s (ApkSim cold) and 1.9 s (ApkSim warm). They leave out downloads and cache restores.
- On ApkSim, the real-time clock took 6.4 s and the simulated clock 1.6 s.
- Both devices caught all 3 defects in every run. ApkSim's x86_64 image, run under emulation, also passed the working app and caught all 3.
- A class cache from another build saved about 0.8 s. Only 14 of 3,955 classes were translated again.
- Without its snapshot, a warm emulator cold boots and reports no error.

These figures show that the method works. They are not benchmark results, because the Mac is not a GitHub runner. KVM, the emulator action, GitHub's cache and the x86_64 emulator are still untested.

## Goals / Non-Goals

**Goals:**
- A difference in results should come from the device, not from the setup around it.
- Every number in the report can be traced to a raw file.
- The ApkSim script and the emulator test script run the same way in CI and by hand on a Linux machine. In CI, an action starts the emulator.

**Non-Goals:**
- Finding the fastest possible setup for either device.
- A general benchmark framework for other apps.

## Decisions

### Flow

```
  build job -------------> prepare job -----------> benchmark jobs
  APKs + checksums         fills warm caches        4 configurations x 10 rounds
       |                                                   |
       +--> defect jobs (patched APKs, not timed)          |
                     |                                     |
                     +-------------> report job <----------+
                                     results.json + report.md
```

### Layout

```
benchmark/
  versions.env      pinned versions and digests
  devices/          emulator.sh: install and test on a running emulator
                    apksim.sh: prepare, start, test, stop
  defects/          3 patches
  lib/              phase timer and resource sampler
  report/           Python report generator and its tests
  results/          published raw results and report
.github/workflows/  smoke.yml, benchmark.yml
```

Scripts are Bash and standard-library Python, so the harness adds no packages of its own.

### Pinned versions

ApkSim 0.104.0 by image digest, the `android-37.0;google_atd;x86_64` system image, and `ubuntu-24.04` runners. Workflow actions are pinned by commit SHA. For annotated tags such as the emulator action's `v2.38.0`, this is the commit the tag points to (`a421e43855164a8197daf9d8d40fe71c6996bb0d`), not the tag's own SHA. The emulator program is the latest stable version, recorded in every result; if it changes partway through a benchmark, that benchmark is invalid. GitHub updates the runner image itself, so each result records its version.

The ATD image is a slimmed-down image made for automated tests, which makes the emulator a strong baseline. *Alternative:* the standard image is more common but would flatter ApkSim.

### Emulator started by `android-emulator-runner`

The emulator runs through `ReactiveCircus/android-emulator-runner` (v2.38.0), which many Android teams already use. A workflow step enables KVM first. Phases are timed as follows:

- **Setup:** from just before KVM is enabled, including any cache restore, until the action's `pre-emulator-launch-script`, which runs just before boot.
- **Device start:** from that script until `emulator.sh` begins.
- **Installation and tests:** timed inside `emulator.sh`.

`api-level` must be the quoted string `'37.0'`, because YAML reads an unquoted `37.0` as a number. The runner already has that platform and the build tools, so setup mostly downloads the emulator and system image.

The runner's own SDK command-line tools (12.0) are too old for API level 37.0: they create a virtual device for `android-0`, which starts but stays offline. The action keeps the tools it finds, so a step replaces them with version 20.0, the one the action would install itself. This happens before timing starts, because it only makes up for the runner image.

The emulator gets all 4 CPUs, because the action's default of 2 would handicap it. Animations are disabled, and the other options stay at the action's defaults except where warm runs need a snapshot. Warm runs set `force-avd-creation: false` and load the snapshot without saving it again.

The action's `emulator-build` option is not used. It downloads the chosen build on every run, in addition to the latest one and even with a warm cache, which would make the emulator look slower than it is. The cost is that a later rerun may use a newer emulator.

*Alternative:* our own script could pin the emulator, but it would be more code to maintain and less like what teams run.

### Cold and warm

| | Cold | Warm |
|---|---|---|
| Emulator | Downloads the emulator and system image, full boot | Both restored from cache, boots from a saved snapshot |
| ApkSim | Pulls the image, empty class cache | Image restored from cache, translated classes restored |

Restore time counts as setup. The prepare job fills the caches once per benchmark, keyed by tool versions and the workflow run ID. Benchmark jobs only read them.

The ApkSim class cache is filled by running the tests against the "history is listed oldest first" defect build, not the measured APK. In real CI the app changes with almost every commit, so a cache made from the same APK would flatter ApkSim. The emulator snapshot is taken before any app is installed.

In the local trial, the compressed caches came to about 3 GB: 1.2 GB for the emulator's snapshot and device files, 0.8 GB for its system image, 0.4 GB for the emulator, 0.6 GB for the ApkSim image and 20 MB for its classes. That fits GitHub's 10 GB limit, but a few benchmarks in a row could push out older caches.

The ApkSim image is about the same size in the cache as in its registry, so a warm run may save little setup time. The benchmark will show whether it does.

A warm emulator run is valid only if the emulator's log says the snapshot loaded, because a missing snapshot causes a silent cold boot.

### One process, simulated clock

ApkSim runs through its `instrument.py` with `--shards 1`, which matches one emulator and writes JUnit XML. The main results use its default simulated clock, because that is what a team adopting it would get. After the timed job total is recorded, each ApkSim job runs the 12 tests twice more: once normally and once with `--realtime-clock`. Comparing only these two shows how much of the gain comes from skipping idle time. The timed run is left out because the later runs may reuse classes it translated. Odd rounds run the normal clock first and even rounds the real-time clock, so neither always benefits from going second.

### Total job time

The total starts before the first device-specific step and stops when the test results are saved. For the emulator, that includes enabling KVM and excludes shutdown. Steps that are the same for both devices, such as checkout and downloading the APKs, happen before the start. This is therefore not the job duration GitHub shows.

### Seeded defects

| Defect | Test expected to catch it |
|---|---|
| History is listed oldest first | `historyIsNewestFirstAndGrouped` |
| Cancelling "Clear history" clears it anyway | `keepsHistoryAfterCancelling` |
| The calculator's ViewModel does not survive when the screen is recreated, so the input is lost | `inputSurvivesRecreation` |

These defects involve the database, a dialog and screen recreation, where a simulator could plausibly differ from the emulator. *Alternative:* calculation and formatting defects are mostly plain Kotlin logic and would say little about the device. Removing only the saved-state code is not used either: recreation keeps the ViewModel, so all 12 tests still pass.

Each defect is a patch applied to a temporary checkout. Each defective build runs once on each device. If either device misses a defect or has an inconclusive run, the build runs twice more on both devices, and all runs are reported. Repeating on both shows whether the emulator catches the defect reliably. Catching it only sometimes is "inconsistent", which counts as a reliability loss if the emulator always catches it.

### Resource measurement

A sampler reads `/proc` 10 times per second for the whole runner and reports use above the level measured just before setup. ApkSim's tests finish in 2 to 3 seconds, and in the local trial sampling twice per second missed most of a short memory peak. This covers QEMU, Docker and helper processes equally. *Alternative:* per-process figures miss kernel and container overhead and differ between tools.

Used memory is the total minus what Linux reports as available, minus the freed pages it keeps in a list per CPU. Those pages are free but not reported as available. On the runners the lists held up to 1 GB, and a known 400 MB load was often measured as less than 100 MB. With the correction, 48 readings on four runners were between 386 and 406 MB.

### Statistics

Medians with the interquartile range, and a bootstrap 95% confidence interval for the difference in medians. The bootstrap uses a fixed seed, so reports are repeatable. The rules for the verdict are in the spec and fixed before any results exist.

Time and resources get separate cold and warm verdicts, because ApkSim could win one and lose the other. Each needs at least 8 valid runs per configuration, which tolerates two infrastructure failures in 10 rounds. Benchmarks with fewer than 8 rounds can test the harness but always report "not enough data".

The emulator is the reference but can be flaky too. Tests that are flaky on it are listed separately and count against ApkSim only if they fail significantly more often there. With 1 failure in 10 on the emulator, that means at least 6 in 10 on ApkSim.

Ten passes in 10 rounds still allow a true failure rate of about 26% (one-sided 95% bound), or about 31% with 8 valid runs, so the report says "no reliability loss found" and gives this limit. *Alternative:* more rounds would narrow it, but at a high cost in CI time.

### Local first

The local trial already showed that both devices run the tests, so no throwaway workflow is needed. Everything that can be checked on a developer's machine is built and checked there first. Nothing is pushed until the owner asks. The first run on GitHub is then a 1-round trial of the real workflow, which covers what could not be tested locally. If it shows a device cannot run the tests there, stop and revisit the plan.

### Trusting and repeating a result

The collected results record the address of the workflow run and its commit, and the report links to both. GitHub deletes logs and artifacts after a while, so the raw files in the repository are the lasting record. The smoke check runs the benchmark's own tests, so that a change cannot quietly break the statistics or the verdict. The workflows need no secrets, so a fork can run them unchanged.

### Security

Workflows get read-only permissions. The smoke check uses no secrets, so pull requests from forks are safe. Publishing results to the repository is done by a person, not by a workflow.

## Risks / Trade-offs

- [Results from 12 tests on a small app may not apply to larger projects] → Report device start and test time separately, and state the limit.
- [The emulator version is not pinned] → Record it, and mark a benchmark invalid if it changes partway through.
- [Runner hardware varies between jobs] → Use 10 rounds, record the CPU model and report the spread.
- [ApkSim changes quickly; three versions were released in two days] → Pin the digest and treat an upgrade as a new benchmark.
- [The simulated clock can hide timing bugs] → Report real-time results as well and list it as a limitation.
- [Seeded defects were chosen by the benchmark's author] → Publish the patches, and describe detection as evidence for these 3 defects only.
- [Only the debug build is tested, so problems caused by release optimization go unseen] → List it as a limitation in the report.
- [Third-party tools run code in CI] → Pinned digests, read-only permissions and no secrets.
