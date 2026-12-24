"""Decides whether a device caught a seeded defect."""

DETECTED, MISSED, INCONSISTENT, INCONCLUSIVE = "detected", "missed", "inconsistent", "inconclusive"
REPEATS = 2


def caught_by(run, working):
    """The tests that caught the defect in one run, or None if the run is inconclusive.

    A test catches a defect if it passes on the [working] build and fails on the defective one.
    """
    if not working or not run["tests"]:
        return None
    passing = {name for name, test in (working["tests"] or {}).items() if test["outcome"] == "passed"}
    if not passing:
        return None
    tests = sorted(name for name in passing if run["tests"].get(name, {}).get("outcome") == "failed")
    # Without a failure, a run that did not finish says nothing about the tests that are missing.
    return tests if tests or run["status"] == "valid" else None


def verdict(catches):
    """One device's result over all runs of a defect, given what caught_by returned for each."""
    conclusive = [bool(tests) for tests in catches if tests is not None]
    if not conclusive:
        return INCONCLUSIVE
    return DETECTED if all(conclusive) else INCONSISTENT if any(conclusive) else MISSED


def needs_repeats(first_catches):
    """Whether to run the defect again on both devices, given the first run on each."""
    return any(not tests for tests in first_catches)
