#!/usr/bin/env python3
"""Tries the seeded defects on the running emulator and on ApkSim: detect.py BUILDS OUT

Each defect runs once on each device. If either device misses it or its run is inconclusive, it runs
twice more on both, which shows whether the emulator catches it reliably. Nothing here is timed.
"""
import json
import subprocess
import sys
from pathlib import Path

BENCHMARK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCHMARK / "lib"))

import detection
import results


def run_build(builds, out, device, build, attempt):
    """Runs one build on one device and returns its result, or None if there is none."""
    folder = out / f"{build}-{device}-{attempt}"
    timer = [sys.executable, BENCHMARK / "lib/run.py"]
    subprocess.run(
        [*timer, "begin", folder, "--device", device, "--build", build, "--attempt", str(attempt), "--builds", builds],
        check=True,
    )
    print(f"{build} on {device}, run {attempt}: ", end="", flush=True)
    subprocess.run([BENCHMARK / f"devices/{device}.sh", builds / build, folder])
    if not (folder / "result.json").exists():
        subprocess.run([*timer, "finish", folder])
    return results.load(folder / "result.json") if (folder / "result.json").exists() else None


def try_defects(defects, run):
    """The verdict and the tests that caught each defect, by device. run(device, build, attempt) runs one build."""
    working = {device: run(device, "working", 1) for device in results.DEVICES}
    found = {}
    for defect in defects:
        catches = {device: [] for device in results.DEVICES}

        def attempt(number):
            for device in results.DEVICES:
                result = run(device, defect, number)
                catches[device].append(detection.caught_by(result, working[device]) if result else None)

        attempt(1)
        if detection.needs_repeats([catches[device][0] for device in results.DEVICES]):
            for number in range(2, 2 + detection.REPEATS):
                attempt(number)
        found[defect] = {
            device: (detection.verdict(tries), sorted({test for tests in tries for test in tests or ()}), len(tries))
            for device, tries in catches.items()
        }
    return found


def main(builds, out):
    defects = json.loads((BENCHMARK / "defects/defects.json").read_text())
    found = try_defects(defects, lambda *arguments: run_build(builds, out, *arguments))
    for defect, devices in found.items():
        print(f"\n{defects[defect]['title']}")
        for device, (verdict, tests, tries) in devices.items():
            unexpected = "" if tests in ([], [defects[defect]["expected_test"]]) else " (not only the expected test)"
            print(f"  {device}: {verdict} in {tries} run(s) by {', '.join(tests) or 'no test'}{unexpected}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
