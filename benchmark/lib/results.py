"""The raw result format, and the code that reads test output into it.

Each run is one JSON file. A "timed" run is one configuration in one round; a "defect" run is one
build tried on one device, without measurements. `null` means a value should be there but could not
be recorded, and "not applicable" means the configuration has no such thing.
"""
import json
import re
import xml.etree.ElementTree as ElementTree

FORMAT = 1
DEVICES = ("emulator", "apksim")
CACHES = ("cold", "warm")
PHASES = ("setup", "device_start", "installation", "tests")
NOT_APPLICABLE = "not applicable"

# In a shape, a tuple lists alternatives, a dict lists required keys and `{str: ...}` is a map.
NUMBER = (int, float)
TESTS = {str: {"outcome": ("passed", "failed", "skipped"), "seconds": (*NUMBER, None)}}
SPAN = {"start": NUMBER, "end": NUMBER, "seconds": NUMBER}
COMMON = {
    "format": (FORMAT,),
    "device": DEVICES,
    "status": ("valid", "invalid", "failed"),
    "problems": [str],
    "environment": {
        "commit": str,
        "app_sha256": str,
        "test_sha256": str,
        "api_level": (int, None),
        "runner_image": str,
        "cpu_model": str,
        "cpu_count": int,
        "versions": {str: str},
    },
    "tests": (TESTS, None),
}
CLOCK_RUN = {"seconds": NUMBER, "tests": TESTS}
SHAPES = {
    "timed": COMMON | {
        "kind": ("timed",),
        "cache": CACHES,
        "round": int,
        "job": {"start": NUMBER, "end": (*NUMBER, None), "seconds": (*NUMBER, None)},
        "phases": {phase: (SPAN, NOT_APPLICABLE, None) for phase in PHASES},
        "resources": (
            {"peak_memory_mb": NUMBER, "cpu_seconds": NUMBER, "downloaded_bytes": int, "samples_per_second": NUMBER},
            None,
        ),
        "clock": ({"first": ("simulated", "real"), "simulated": CLOCK_RUN, "real": CLOCK_RUN}, NOT_APPLICABLE, None),
    },
    "defect": COMMON | {"kind": ("defect",), "build": str, "attempt": int},
}


def mismatches(value, shape, path="result"):
    """Every way in which [value] does not have the given shape."""
    if isinstance(shape, tuple):
        found = [mismatches(value, option, path) for option in shape]
        if [] in found:
            return []
        # Explain the difference from the alternative that has the same type, if there is one.
        nested = [f for option, f in zip(shape, found) if isinstance(option, dict) and isinstance(value, dict)]
        return nested[0] if nested else [f"{path}: {value!r} is not allowed"]
    if isinstance(shape, type):
        ok = isinstance(value, shape) and not isinstance(value, bool)
        return [] if ok else [f"{path}: {value!r} is not {shape.__name__}"]
    if isinstance(shape, list):
        if not isinstance(value, list):
            return [f"{path}: {value!r} is not a list"]
        return [m for i, item in enumerate(value) for m in mismatches(item, shape[0], f"{path}[{i}]")]
    if isinstance(shape, dict):
        if not isinstance(value, dict):
            return [f"{path}: {value!r} is not an object"]
        if str in shape:
            return [m for key, item in value.items() for m in mismatches(item, shape[str], f"{path}.{key}")]
        return (
            [f"{path}.{key}: missing" for key in shape if key not in value]
            + [f"{path}.{key}: unknown" for key in value if key not in shape]
            + [m for key in shape if key in value for m in mismatches(value[key], shape[key], f"{path}.{key}")]
        )
    return [] if value == shape and type(value) is type(shape) else [f"{path}: {value!r} is not {shape!r}"]


def missing_measurements(result):
    """What a timed run should have recorded but did not."""
    missing = [name for name in ("tests", "resources") if result[name] is None]
    missing += ["total job time"] if result["job"]["seconds"] is None else []
    return missing + [f"{phase} time" for phase in PHASES if result["phases"][phase] is None]


def validate(result):
    """Every problem with the result file itself. A failed run can still be a correct result file."""
    kind = result.get("kind") if isinstance(result, dict) else None
    if kind not in SHAPES:
        return [f"result.kind: {kind!r} is not allowed"]
    errors = mismatches(result, SHAPES[kind])
    if errors:
        return errors
    if (result["status"] == "valid") != (not result["problems"]):
        errors.append("result.problems: must be empty for a valid run, and only then")
    if result["status"] == "valid":
        missing = missing_measurements(result) if kind == "timed" else [] if result["tests"] else ["tests"]
        errors += [f"result: a valid run must have its {name}" for name in missing]
        errors += [] if result["tests"] else ["result.tests: a valid run must have at least one test"]
    return errors


def load(path):
    with open(path) as file:
        result = json.load(file)
    errors = validate(result)
    if errors:
        raise ValueError(f"{path}: " + "; ".join(errors))
    return result


def read_instrumentation(text):
    """Tests in the output of `am instrument -r`, and why the run is incomplete, if it is."""
    tests, fields, running = {}, {}, None
    for line in text.replace("\r", "").split("\n"):
        if match := re.match(r"INSTRUMENTATION_STATUS: (\w+)=(.*)", line):
            fields[match[1]] = match[2]
        elif match := re.match(r"INSTRUMENTATION_STATUS_CODE: (-?\d+)", line):
            name, code = f"{fields.get('class')}#{fields.get('test')}", int(match[1])
            running = name if code == 1 else None
            if code != 1:
                outcome = {0: "passed", -3: "skipped", -4: "skipped"}.get(code, "failed")
                tests[name] = {"outcome": outcome, "seconds": None}
            fields = {}
    code = re.search(r"^INSTRUMENTATION_CODE: (-?\d+)", text, re.MULTILINE)
    if code and code[1] == "-1":
        return tests, None if tests else "no tests ran"
    if code and running:
        # The device reports that the app died, so the test that was running did fail.
        tests[running] = {"outcome": "failed", "seconds": None}
        return tests, f"the app crashed during {running}"
    return tests, "the test run did not finish"


def read_junit(path):
    """Tests in ApkSim's JUnit file, why the run is incomplete, if it is, and the time before the first test."""
    suite = ElementTree.parse(path).getroot()
    tests, problem = {}, None
    for case in suite.iter("testcase"):
        name = f"{case.get('classname')}#{case.get('name')}"
        bad = case.find("failure") is not None or case.find("error") is not None
        if not re.fullmatch(r"[\w.$]+#\w+(\[.*])?", name):
            # An entry for a process that ended without accounting for its tests, not for a test.
            problem = f"the test run did not finish: {name}"
            continue
        outcome = "failed" if bad else "skipped" if case.find("skipped") is not None else "passed"
        tests[name] = {"outcome": outcome, "seconds": float(case.get("time", 0))}
    before = suite.find("properties/property[@name='apksim.run.first_test_seconds']")
    return tests, problem or (None if tests else "no tests ran"), None if before is None else float(before.get("value"))
