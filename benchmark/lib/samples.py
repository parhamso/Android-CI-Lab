"""Made-up results for the tests."""
import results


def timed(device="emulator", cache="cold", number=1, seconds=(40, 20, 1, 12), tests=None, **changes):
    """A complete timed run, whose phases take the given seconds."""
    phases, start = {}, 1000.0
    for phase, length in zip(results.PHASES, seconds):
        if phase == "installation" and device == "apksim":
            phases[phase] = results.NOT_APPLICABLE
            continue
        phases[phase] = {"start": start, "end": start + length, "seconds": length}
        start += length
    tests = tests or {"a.B#one": "passed", "a.B#two": "passed"}
    tests = {name: {"outcome": outcome, "seconds": 0.5} for name, outcome in tests.items()}
    clock = {
        "first": "simulated" if number % 2 else "real",
        "simulated": {"seconds": 2.0, "tests": tests},
        "real": {"seconds": 6.0, "tests": tests},
    }
    return {
        "format": 1,
        "kind": "timed",
        "device": device,
        "cache": cache,
        "round": number,
        "status": "valid",
        "problems": [],
        "environment": {
            "commit": "abc",
            "app_sha256": "app",
            "test_sha256": "test",
            "api_level": 37,
            "runner_image": "ubuntu24 1",
            "cpu_model": "CPU",
            "cpu_count": 4,
            "versions": {"emulator": "37.3.10"} if device == "emulator" else {"apksim": "0.104.0"},
        },
        "job": {"start": 1000.0, "end": start, "seconds": start - 1000},
        "phases": phases,
        "resources": {"peak_memory_mb": 3000.0, "cpu_seconds": 90.0, "downloaded_bytes": 10**9, "samples_per_second": 20.0},
        "tests": tests,
        "clock": clock if device == "apksim" else results.NOT_APPLICABLE,
    } | changes


def defect(device, build, failing=(), number=1, **changes):
    """A run of one build in which the given tests fail."""
    example = timed(device, tests={name: "failed" if name in failing else "passed" for name in ("a.B#one", "a.B#two")})
    keys = ("format", "device", "status", "problems", "environment", "tests")
    return {key: example[key] for key in keys} | {"kind": "defect", "build": build, "attempt": number} | changes
