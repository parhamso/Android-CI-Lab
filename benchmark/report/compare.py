"""The statistics behind the report. The rules were fixed before there were any results."""
import math
import random
import statistics

MINIMUM_RUNS = 8
RESAMPLES = 10_000
SIGNIFICANCE = 0.05

REDUCED, INCREASED, NO_DIFFERENCE, NOT_ENOUGH = "reduced", "increased", "no clear difference", "not enough data"


def quartiles(values):
    """The lower quartile, median and upper quartile."""
    if len(values) == 1:
        return values[0], values[0], values[0]
    return tuple(statistics.quantiles(values, n=4, method="inclusive"))


def interval(new, old):
    """A bootstrap 95% confidence interval for the difference between the medians, new minus old."""
    # A fixed seed, so that the same results always give the same report.
    source = random.Random(1)
    differences = sorted(
        statistics.median(source.choices(new, k=len(new))) - statistics.median(source.choices(old, k=len(old)))
        for _ in range(RESAMPLES)
    )
    return differences[int(0.025 * RESAMPLES)], differences[int(0.975 * RESAMPLES) - 1]


def compare(new, old):
    """Whether [new] is lower than [old], with the difference between their medians and its interval."""
    if min(len(new), len(old)) < MINIMUM_RUNS:
        return NOT_ENOUGH, None, None
    low, high = interval(new, old)
    verdict = REDUCED if high < 0 else INCREASED if low > 0 else NO_DIFFERENCE
    return verdict, statistics.median(new) - statistics.median(old), (low, high)


def fails_more_often(new_failures, new_runs, old_failures, old_runs):
    """One-sided Fisher's exact test: whether [new] fails significantly more often than [old]."""
    failures, runs = new_failures + old_failures, new_runs + old_runs
    chance = sum(
        math.comb(new_runs, k) * math.comb(old_runs, failures - k)
        for k in range(new_failures, min(failures, new_runs) + 1)
        if failures - k <= old_runs
    ) / math.comb(runs, failures)
    return chance < SIGNIFICANCE


def unnoticed_failure_rate(runs):
    """The highest failure rate that [runs] passes in a row do not rule out, at 95% confidence."""
    return 1 - 0.05 ** (1 / runs)


class Outcomes:
    """How one test did over the valid runs of one configuration."""

    def __init__(self, runs, test):
        outcomes = [run["tests"].get(test, {"outcome": "absent"})["outcome"] for run in runs]
        self.passed = outcomes.count("passed")
        self.failed = outcomes.count("failed")
        self.skipped = outcomes.count("skipped")
        self.absent = outcomes.count("absent")
        self.ran = self.passed + self.failed
        self.missing = self.skipped + self.absent

    @property
    def flaky(self):
        return self.passed > 0 and self.failed > 0

    @property
    def rate(self):
        return f"{self.failed} of {self.ran}"


def compare_tests(runs):
    """Compares every test between the devices, cold with cold and warm with warm.

    [runs] has the valid runs of each (device, cache). Returns the reliability losses for ApkSim, and
    other observations that do not count against it.
    """
    losses, notes = [], []
    tests = sorted({test for group in runs.values() for run in group for test in run["tests"]})
    for test in tests:
        emulator = {cache: Outcomes(runs["emulator", cache], test) for cache in ("cold", "warm")}
        apksim = {cache: Outcomes(runs["apksim", cache], test) for cache in ("cold", "warm")}
        flaky_on_emulator = any(outcomes.flaky for outcomes in emulator.values())
        if flaky_on_emulator:
            rates = "; ".join(
                f"{cache}: failed {emulator[cache].rate} on the emulator and {apksim[cache].rate} on ApkSim"
                for cache in ("cold", "warm")
            )
            notes.append((test, f"flaky on the emulator ({rates})"))
        for cache in ("cold", "warm"):
            old, new = emulator[cache], apksim[cache]
            if new.flaky and not flaky_on_emulator:
                losses.append((test, f"flaky only on ApkSim, {cache}: failed {new.rate}"))
            elif new.flaky:
                notes.append((test, f"also flaky on ApkSim, {cache}: failed {new.rate}"))
            if not runs["emulator", cache] or not runs["apksim", cache]:
                continue
            if new.missing and not old.missing:
                what = "skipped" if not new.absent else "absent" if not new.skipped else "absent or skipped"
                losses.append((test, f"missing on ApkSim, {cache}: {what} in {new.missing} of {len(runs['apksim', cache])} runs"))
            elif new.missing or old.missing:
                notes.append((test, f"not run every time, {cache}: missing {old.missing} times on the emulator and {new.missing} on ApkSim"))
            if not old.ran or not new.ran:
                continue
            if flaky_on_emulator:
                if fails_more_often(new.failed, new.ran, old.failed, old.ran):
                    losses.append((test, f"fails significantly more often on ApkSim, {cache}: {new.rate} against {old.rate}"))
            elif not old.failed and not new.passed:
                losses.append((test, f"disagrees, {cache}: always passes on the emulator and always fails on ApkSim"))
            elif not old.passed and not new.failed:
                losses.append((test, f"disagrees, {cache}: always passes on ApkSim and always fails on the emulator"))
            elif not old.passed and not new.passed:
                notes.append((test, f"always fails on both devices, {cache}"))
    return losses, notes


def clock_effect(runs):
    """Seconds with the simulated clock, with the real clock, and saved by the first, from the paired runs."""
    pairs = [(run["clock"]["simulated"]["seconds"], run["clock"]["real"]["seconds"]) for run in runs if run["clock"]]
    if not pairs:
        return None
    simulated, real = zip(*pairs)
    return statistics.median(simulated), statistics.median(real), statistics.median(r - s for s, r in pairs), len(pairs)
