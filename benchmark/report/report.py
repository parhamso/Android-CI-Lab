#!/usr/bin/env python3
"""Writes RESULTS/report.md from the raw results in RESULTS: report.py RESULTS

The report depends on nothing but those files, so the same files always give the same report.
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

BENCHMARK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BENCHMARK / "lib"), str(BENCHMARK / "report")]

import compare
import detection
import results

NAMES = {"emulator": "Emulator", "apksim": "ApkSim"}
CONFIGURATIONS = [(device, cache) for cache in results.CACHES for device in results.DEVICES]
PHASE_NAMES = {"setup": "Setup", "device_start": "Device start", "installation": "App installation", "tests": "Tests"}
NOT_ENOUGH = "Not enough data"

LIMITATIONS = """\
- **One small app.** The results come from 12 tests that take seconds. A larger test suite spends relatively less time on setup and device start, so the gain could be quite different.
- **Simulated clock.** ApkSim skips idle time by default, which can hide timing bugs that would show on a device.
- **Debug build only.** The optimized release build is not tested, so problems caused by optimization go unseen.
- **Features this app does not use.** It has one screen, a local database and dialogs. Nothing here says how ApkSim handles networking, permissions, notifications, background work, the camera, web views, native code or moving between apps.
- **One Android version.** Both devices run API level 37, the only one that ApkSim offers.
- **Three defects.** They were chosen by the benchmark's author. Catching them is evidence for these defects only.
- **Where device start ends.** ApkSim loads the app as part of starting, so its device start includes what the emulator does during installation and at the beginning of its tests. The total is not affected.
- **Shared runners.** GitHub's machines differ from job to job. The spread of the results shows how much that matters.
- **The emulator program is not pinned.** It is the latest stable version, so a later benchmark may use another one."""


class Benchmark:
    def __init__(self, folder):
        self.information = json.loads((folder / "benchmark.json").read_text())
        self.rounds = self.information["rounds"]
        self.defects = json.loads((BENCHMARK / "defects/defects.json").read_text())
        self.timed = [results.load(path) for path in sorted((folder / "runs").glob("*.json"))]
        self.defect_runs = [results.load(path) for path in sorted((folder / "defects").glob("*.json"))]
        self.valid = {
            configuration: [
                run for run in self.timed
                if (run["device"], run["cache"]) == configuration and run["status"] == "valid"
            ]
            for configuration in CONFIGURATIONS
        }
        self.mixed = self.find_mixed_inputs()

    def find_mixed_inputs(self):
        """What should have been the same in all runs but was not. This makes the whole benchmark invalid."""
        def used(runs, value):
            return sorted({str(found) for run in runs if (found := value(run["environment"]))})

        everything = self.timed + self.defect_runs
        checks = {
            "emulator versions": used(everything, lambda e: e["versions"].get("emulator")),
            "ApkSim versions": used(everything, lambda e: e["versions"].get("apksim")),
            "API levels": used(everything, lambda e: e["api_level"]),
            "commits": used(everything, lambda e: e["commit"]),
            "types of runner": used(everything, lambda e: e["runner_image"].split()[0]),
            "app builds": used(self.timed, lambda e: e["app_sha256"]),
            "test builds": used(everything, lambda e: e["test_sha256"]),
        }
        return [f"{len(found)} different {name}: {', '.join(found)}" for name, found in checks.items() if len(found) > 1]

    def measured(self, device, cache, measure):
        """One measurement from every valid run, or None if the configuration has no such thing."""
        values = [measure(run) for run in self.valid[device, cache]]
        return None if results.NOT_APPLICABLE in values else values

    def compare(self, cache, measure):
        new, old = (self.measured(device, cache, measure) for device in ("apksim", "emulator"))
        if new is None or old is None:
            return None
        return compare.compare(new, old), statistics.median(old) if old else None

    def defect_verdicts(self):
        """For each defect and device: the verdict, how many runs caught it, how many ran and the tests that did."""
        runs = {}
        for run in self.defect_runs:
            runs.setdefault((run["build"], run["device"]), []).append(run)
        found = {}
        for defect in self.defects:
            for device in results.DEVICES:
                working = runs.get(("working", device), [None])[0]
                tries = [detection.caught_by(run, working) for run in runs.get((defect, device), [])]
                caught = sum(bool(tests) for tests in tries)
                tests = sorted({test for tests in tries for test in tests or ()})
                found[defect, device] = detection.verdict(tries), caught, len(tries), tests
        return found

    def reliability(self):
        """The verdict on reliability, the losses behind it and other observations."""
        losses, notes = compare.compare_tests(self.valid)
        losses = [f"`{short(test)}` {reason}" for test, reason in losses]
        notes = [f"`{short(test)}` {reason}" for test, reason in notes]
        verdicts = self.defect_verdicts()
        for defect, details in self.defects.items():
            emulator, apksim = (verdicts[defect, device] for device in results.DEVICES)
            if emulator[0] == detection.DETECTED and apksim[0] in (detection.MISSED, detection.INCONSISTENT):
                losses.append(
                    f"The defect \"{details['title']}\" is {apksim[0]} on ApkSim (caught in {apksim[1]} of {apksim[2]} runs), "
                    f"and the emulator always catches it"
                )
            elif emulator[0] in (detection.MISSED, detection.INCONSISTENT):
                notes.append(
                    f"The defect \"{details['title']}\" is {emulator[0]} on the emulator (caught in {emulator[1]} of "
                    f"{emulator[2]} runs), so it says nothing about ApkSim's reliability"
                )
        fewest = min(map(len, self.valid.values()))
        inconclusive = any(verdict[0] == detection.INCONCLUSIVE for verdict in verdicts.values())
        if losses:
            return "A reliability loss was found", losses, notes
        if fewest < compare.MINIMUM_RUNS or inconclusive:
            return NOT_ENOUGH, losses, notes
        usable = sum(verdicts[defect, "emulator"][0] == detection.DETECTED for defect in self.defects)
        return (
            f"No reliability loss found, based on at least {fewest} valid runs of each configuration and {usable} "
            f"defects that the emulator detects. A test that fails up to {compare.unnoticed_failure_rate(fewest):.0%} "
            f"of the time on ApkSim could still have gone unnoticed, so this does not show that ApkSim is as reliable "
            f"as the emulator"
        ), losses, notes


def short(test):
    """A test's name without its package."""
    return test.rsplit(".", 1)[-1] if "[" not in test else test


def plural(count, noun):
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def seconds(value):
    return f"{value:.1f} s"


def megabytes(value):
    return f"{value:,.0f} MB"


# What is measured, how to read it from a run and how to write it.
TOTAL = "Total job time", lambda run: run["job"]["seconds"], seconds
MEMORY = "Peak memory", lambda run: run["resources"]["peak_memory_mb"], megabytes
CPU = "CPU time", lambda run: run["resources"]["cpu_seconds"], seconds
DOWNLOADS = "Downloaded", lambda run: run["resources"]["downloaded_bytes"] / 1e6, megabytes


def phase_seconds(phase):
    def measure(run):
        value = run["phases"][phase]
        return value if value == results.NOT_APPLICABLE else value["seconds"]
    return measure


PHASE_MEASURES = [(PHASE_NAMES[phase], phase_seconds(phase), seconds) for phase in results.PHASES]


def table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def difference(benchmark, cache, measure, write):
    """A sentence on how ApkSim compares with the emulator."""
    compared = benchmark.compare(cache, measure)
    if compared is None:
        return "Not applicable"
    (verdict, change, bounds), old = compared
    if verdict == compare.NOT_ENOUGH:
        return NOT_ENOUGH
    if verdict == compare.NO_DIFFERENCE:
        low, high = (("−" if bound < 0 else "+") + write(abs(bound)) for bound in bounds)
        return f"No clear difference (95% CI {low} to {high})"
    low, high = sorted(map(abs, bounds))
    share = f" ({abs(change) / old:.0%})" if old else ""
    better, word = ("ApkSim", "less") if verdict == compare.REDUCED else ("The emulator", "more")
    amount = f"{write(abs(change))} {word}{share}"
    amount = amount if verdict == compare.REDUCED else f"ApkSim needs {amount}"
    return f"{better} is better: {amount}, 95% CI {write(low)} to {write(high)}"


def verdict_cell(benchmark, cache, measure, write):
    compared = benchmark.compare(cache, measure)
    verdict = compared[0][0]
    if verdict == compare.NOT_ENOUGH:
        return f"**{NOT_ENOUGH}**"
    return f"**{verdict.capitalize()}.** {difference(benchmark, cache, measure, write)}"


def spread(values, write):
    if values is None:
        return "Not applicable"
    if not values:
        return "–"
    low, median, high = compare.quartiles(values)
    return f"{write(median)} ({write(low)} to {write(high)})"


def verdict_section(benchmark, reliability):
    if benchmark.mixed:
        reasons = "\n".join(f"- {reason}" for reason in benchmark.mixed)
        return f"**This benchmark is invalid, so there is no verdict.** Its runs did not all use the same inputs:\n\n{reasons}"
    rows = [
        [question, *(verdict_cell(benchmark, cache, measure, write) for cache in results.CACHES)]
        for question, (_, measure, write) in (
            ("Did ApkSim reduce time?", TOTAL),
            ("Did ApkSim reduce memory use?", MEMORY),
            ("Did ApkSim reduce CPU use?", CPU),
        )
    ]
    verdict, losses, _ = reliability
    listed = "".join(f"\n- {loss}" for loss in losses)
    return table(["Question", "Cold", "Warm"], rows) + f"\n\n**Reliability: {verdict[0].lower() + verdict[1:]}.**" + (f"\n{listed}" if listed else "")


def performance_section(benchmark):
    parts = [
        "Each cell shows the median and, in brackets, the middle half of the valid runs. "
        "Differences are between medians, with a bootstrap 95% confidence interval (CI).",
    ]
    for cache in results.CACHES:
        counts = [f"{NAMES[device]} ({plural(len(benchmark.valid[device, cache]), 'valid run')})" for device in results.DEVICES]
        rows = [
            [
                name,
                *(spread(benchmark.measured(device, cache, measure), write) for device in results.DEVICES),
                difference(benchmark, cache, measure, write),
            ]
            for name, measure, write in (TOTAL, *PHASE_MEASURES, MEMORY, CPU, DOWNLOADS)
        ]
        parts.append(f"### {cache.capitalize()}\n\n" + table(["Measurement", *counts, "ApkSim against the emulator"], rows))
    parts.append(
        "Memory, CPU time and downloads cover the whole machine, above its level just before setup. "
        "Downloads include restored caches."
    )
    return "\n\n".join(parts)


def bottleneck_section(benchmark):
    rows = []
    for device, cache in CONFIGURATIONS:
        medians = {}
        for name, measure, _ in PHASE_MEASURES:
            values = benchmark.measured(device, cache, measure)
            medians[name] = None if values is None else statistics.median(values) if values else 0
        total = sum(filter(None, medians.values()))
        cells = [
            "Not applicable" if value is None else f"{seconds(value)} ({value / total:.0%})" if total else "–"
            for value in medians.values()
        ]
        longest = max(medians, key=lambda name: medians[name] or 0) if total else "–"
        rows.append([f"{NAMES[device]}, {cache}", *cells, longest])
    return table(["Configuration", *PHASE_NAMES.values(), "Longest phase"], rows)


def clock_section(benchmark):
    rows = []
    for cache in results.CACHES:
        effect = compare.clock_effect(benchmark.valid["apksim", cache])
        if effect:
            simulated, real, saved, count = effect
            rows.append([cache.capitalize(), str(count), seconds(simulated), seconds(real), seconds(saved)])
    text = (
        "After each timed ApkSim run, the tests ran twice more: once with the simulated clock and once with the real "
        "one. These runs count towards nothing else."
    )
    if not rows:
        return f"{text}\n\n{NOT_ENOUGH}."
    return f"{text}\n\n" + table(["Job", "Pairs", "Simulated clock", "Real clock", "Median saving"], rows)


def reliability_section(benchmark, reliability):
    _, losses, notes = reliability
    rows = []
    for device, cache in CONFIGURATIONS:
        outcomes = Counter(test["outcome"] for run in benchmark.valid[device, cache] for test in run["tests"].values())
        sizes = sorted({len(run["tests"]) for run in benchmark.valid[device, cache]})
        rows.append([
            f"{NAMES[device]}, {cache}", str(len(benchmark.valid[device, cache])), " or ".join(map(str, sizes)) or "–",
            *(str(outcomes[outcome]) for outcome in ("passed", "failed", "skipped")),
        ])
    parts = [
        table(["Configuration", "Valid runs", "Tests per run", "Passed", "Failed", "Skipped"], rows),
        "**Counts against ApkSim:**" + ("\n\n" + "\n".join(f"- {loss}" for loss in losses) if losses else " nothing."),
        "**Other observations:**" + ("\n\n" + "\n".join(f"- {note}" for note in notes) if notes else " none."),
        "### Seeded defects",
    ]
    verdicts, rows = benchmark.defect_verdicts(), []
    for defect, details in benchmark.defects.items():
        cells = []
        for device in results.DEVICES:
            verdict, caught, tries, tests = verdicts[defect, device]
            by = f" by {', '.join(f'`{short(test)}`' for test in tests)}" if tests else ""
            cells.append(f"{verdict.capitalize()}: {caught} of {plural(tries, 'run')}{by}")
        rows.append([details["title"], *cells])
    parts.append(table(["Defect", *(NAMES[device] for device in results.DEVICES)], rows))
    return "\n\n".join(parts)


def failure_section(benchmark):
    rows, recorded = [], {(run["device"], run["cache"], run["round"]) for run in benchmark.timed}
    for run in benchmark.timed:
        if run["status"] != "valid":
            rows.append([f"{NAMES[run['device']]}, {run['cache']}", f"Round {run['round']}", run["status"].capitalize(), "; ".join(run["problems"])])
    for device, cache in CONFIGURATIONS:
        for number in range(1, benchmark.rounds + 1):
            if (device, cache, number) not in recorded:
                rows.append([f"{NAMES[device]}, {cache}", f"Round {number}", "Missing", "the job left no result"])
    for run in benchmark.defect_runs:
        if run["status"] != "valid":
            rows.append([f"{NAMES[run['device']]}, build `{run['build']}`", f"Run {run['attempt']}", run["status"].capitalize(), "; ".join(run["problems"])])
    rows = [[cell.replace("|", "\\|").replace("\n", " ") for cell in row] for row in rows]
    expected = benchmark.rounds * len(CONFIGURATIONS)
    valid = sum(map(len, benchmark.valid.values()))
    text = f"{valid} of {expected} timed runs were valid."
    return f"{text}\n\n" + table(["Configuration", "Run", "Status", "Reason"], rows) if rows else f"{text} No defect run failed."


def environment_section(benchmark):
    everything = benchmark.timed + benchmark.defect_runs
    lines = [f"- **Commit:** `{benchmark.information['commit']}`"]
    for title, key in (("Runner image", "runner_image"), ("Processor", "cpu_model"), ("CPUs", "cpu_count")):
        counts = Counter(str(run["environment"][key]) for run in everything)
        lines.append(f"- **{title}:** " + "; ".join(f"{value} ({plural(count, 'run')})" for value, count in sorted(counts.items())))
    versions = sorted({item for run in everything for item in run["environment"]["versions"].items()})
    lines += [f"- **{NAMES.get(name, name.replace('_', ' ').capitalize())}:** {version}" for name, version in versions]
    built = "; ".join(f"`{name}` {build['build_seconds']} s" for name, build in benchmark.information["builds"].items())
    lines.append(f"- **Build time:** {built}. Builds after the first reuse its work, and none count towards job times")
    return "\n".join(lines)


def origin(information):
    """Where the results came from."""
    source = information["origin"]
    if not source:
        return "**These results were not produced by GitHub Actions**, so there is no public record of the run."
    commit = information["commit"]
    return (
        f"The results come from [this GitHub Actions run]({source['run']}), which tested commit "
        f"[`{commit[:7]}`]({source['repository']}/tree/{commit})."
    )


def write_report(folder):
    benchmark = Benchmark(folder)
    reliability = benchmark.reliability()
    sections = [
        ("Verdict", verdict_section(benchmark, reliability)),
        ("Performance", performance_section(benchmark)),
        ("Bottlenecks", bottleneck_section(benchmark)),
        ("Simulated clock", clock_section(benchmark)),
        ("Reliability", reliability_section(benchmark, reliability)),
        ("Failed and invalid runs", failure_section(benchmark)),
        ("Limitations", LIMITATIONS),
        ("Environment", environment_section(benchmark)),
    ]
    introduction = (
        f"This report compares running the app's instrumented tests on ApkSim and on the Android Emulator, over "
        f"{plural(benchmark.rounds, 'round')} of four configurations. Cold runs start without caches and warm runs restore them. "
        f"It is generated from the raw results next to it."
    )
    return "\n\n".join(["# ApkSim against the Android Emulator", introduction, origin(benchmark.information), *(f"## {title}\n\n{text}" for title, text in sections)]) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    results_folder = Path(sys.argv[1])
    (results_folder / "report.md").write_text(write_report(results_folder))
    print(f"Wrote {results_folder / 'report.md'}")
