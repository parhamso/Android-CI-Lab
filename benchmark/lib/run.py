#!/usr/bin/env python3
"""Times one run and writes its result file.

The scripts and workflows call this between steps, so its state is kept in the run's folder:

  run.py begin OUT --device D --cache C --round N --builds DIR   check the APKs, then start timing
  run.py begin OUT --device D --build B --attempt N --builds DIR   the same for a defect run, untimed
  run.py mark OUT PHASE [--at TIME]   PHASE ends now, or at TIME
  run.py tests OUT FILE               read the test output, and end the total job time
  run.py problem OUT TEXT             the run is invalid, for this reason
  run.py fail OUT TEXT                the run failed, for this reason
  run.py environment OUT KEY=VALUE... record what the run used
  run.py finish OUT                   write result.json from whatever was recorded
  run.py check OUT                    succeed only if the finished run is valid and no test failed
"""
import argparse
import hashlib
import json
import os
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path

import results


class Run:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.path = self.folder / "state.json"
        self.state = json.loads(self.path.read_text()) if self.path.exists() else None

    def save(self):
        self.path.write_text(json.dumps(self.state, indent=2))


def cpu_model():
    if platform.system() == "Darwin":
        return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            return line.split(":")[1].strip()
    return platform.machine()


def begin(run, args):
    now = time.time()
    run.folder.mkdir(parents=True, exist_ok=True)
    if run.state or any(run.folder.iterdir()):
        sys.exit(f"{run.folder} already has a run")
    build = args.build or "working"
    built = json.loads((args.builds / "builds.json").read_text())
    image = f"{os.environ.get('ImageOS')} {os.environ.get('ImageVersion')}" if "ImageVersion" in os.environ else None
    run.state = {
        "kind": "defect" if args.build else "timed",
        "device": args.device,
        "build": build,
        "attempt": args.attempt,
        "cache": args.cache,
        "round": args.round,
        "problems": [],
        "failed": False,
        "environment": {
            "commit": built["commit"],
            "app_sha256": built["builds"][build]["app_sha256"],
            "test_sha256": built["builds"][build]["test_sha256"],
            "api_level": None,
            "runner_image": image or f"local {platform.system()} {platform.release()}",
            "cpu_model": cpu_model(),
            "cpu_count": os.cpu_count(),
            "versions": {},
        },
        "start": now,
        "marks": {},
        "end": None,
        "sampler": None,
    }
    run.save()
    for apk in ("app", "test"):
        actual = hashlib.sha256((args.builds / build / f"{apk}.apk").read_bytes()).hexdigest()
        if actual != run.state["environment"][f"{apk}_sha256"]:
            fail(run, f"{apk}.apk does not have the checksum recorded by the build")
            finish(run)
            sys.exit(run.state["problems"][-1])
    if run.state["kind"] == "timed":
        if Path("/proc/stat").exists():
            output = run.folder / "resources.json"
            run.state["sampler"] = subprocess.Popen(
                [sys.executable, Path(__file__).with_name("sampler.py"), output],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=(run.folder / "sampler.log").open("w"),
                start_new_session=True,
            ).pid
            wait_for(Path(f"{output}.ready"))
        run.state["start"] = time.time()
    run.save()


def wait_for(path):
    deadline = time.monotonic() + 10
    while not path.exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    return path.exists()


def stop_sampler(run):
    if run.state["sampler"]:
        try:
            os.kill(run.state["sampler"], signal.SIGTERM)
        except ProcessLookupError:
            pass
        run.state["sampler"] = None
        wait_for(run.folder / "resources.json")


def mark(run, phase, at):
    run.state["marks"][phase] = at or time.time()
    run.save()


def tests(run, file):
    before = None
    if file.suffix == ".xml":
        found, incomplete, before = results.read_junit(file)
    else:
        found, incomplete = results.read_instrumentation(file.read_text(errors="replace"))
    (run.folder / "tests.json").write_text(json.dumps(found, indent=2))
    run.state["end"] = time.time()
    run.save()
    stop_sampler(run)
    if before is not None and "launched" in run.state["marks"]:
        # ApkSim starts and loads the app in one go, so its start lasts until the first test.
        run.state["marks"]["device_start"] = run.state["marks"].pop("launched") + before
    if incomplete:
        run.state["problems"].append(incomplete)
    run.save()


def problem(run, text):
    if text not in run.state["problems"]:
        run.state["problems"].append(text)
    run.save()


def fail(run, text):
    run.state["failed"] = True
    problem(run, text)


def environment(run, pairs):
    for pair in pairs:
        key, value = pair.split("=", 1)
        if key == "api_level":
            run.state["environment"]["api_level"] = int(value) if value.isdigit() else None
        else:
            run.state["environment"]["versions"][key] = value
    run.save()


def read(path):
    return json.loads(path.read_text()) if path.exists() else None


def phases(state):
    """Each phase starts when the one before it ends, and the last one ends with the total job time."""
    spans, start = {}, state["start"]
    for phase in results.PHASES:
        if phase == "installation" and state["device"] == "apksim":
            spans[phase] = results.NOT_APPLICABLE
            continue
        end = state["end"] if phase == "tests" else state["marks"].get(phase)
        spans[phase] = None if None in (start, end) else {"start": start, "end": end, "seconds": round(end - start, 3)}
        start = end
    return spans


def finish(run):
    stop_sampler(run)
    state = run.state
    result = {
        "format": results.FORMAT,
        "kind": state["kind"],
        "device": state["device"],
        "status": "valid",
        "problems": list(state["problems"]),
        "environment": state["environment"],
        "tests": read(run.folder / "tests.json"),
    }
    if state["kind"] == "defect":
        result |= {"build": state["build"], "attempt": state["attempt"]}
        missing = [] if result["tests"] else ["tests"]
    else:
        start, end = state["start"], state["end"]
        clock = read(run.folder / "clock.json")
        result |= {
            "cache": state["cache"],
            "round": state["round"],
            "job": {"start": start, "end": end, "seconds": round(end - start, 3) if end else None},
            "phases": phases(state),
            "resources": read(run.folder / "resources.json"),
            "clock": clock if state["device"] == "apksim" else results.NOT_APPLICABLE,
        }
        missing = results.missing_measurements(result)
    if result["problems"] or missing:
        # Without another explanation, a run that has no tests was cut short.
        cut_short = not result["problems"] and not result["tests"]
        result["status"] = "failed" if state["failed"] or cut_short else "invalid"
    if missing:
        result["problems"].append("not recorded: " + ", ".join(missing))
    errors = results.validate(result)
    if errors:
        sys.exit("\n".join(errors))
    (run.folder / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    passed = sum(test["outcome"] == "passed" for test in (result["tests"] or {}).values())
    print(f"{result['status']}: {passed} of {len(result['tests'] or {})} tests passed", *result["problems"], sep="\n  ")


def check(run):
    result = results.load(run.folder / "result.json")
    failed = [name for name, test in (result["tests"] or {}).items() if test["outcome"] == "failed"]
    if failed or result["status"] != "valid":
        sys.exit("\n".join(["The check failed:", *result["problems"], *(f"{name} failed" for name in failed)]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("begin", "mark", "tests", "problem", "fail", "environment", "finish", "check"):
        command = commands.add_parser(name)
        command.add_argument("out", type=Path)
        if name == "begin":
            command.add_argument("--device", choices=results.DEVICES, required=True)
            command.add_argument("--cache", choices=results.CACHES)
            command.add_argument("--round", type=int)
            command.add_argument("--build")
            command.add_argument("--attempt", type=int)
            command.add_argument("--builds", type=Path, required=True)
        elif name == "mark":
            command.add_argument("phase", choices=("launched", *results.PHASES[:-1]))
            command.add_argument("--at", type=float)
        elif name == "tests":
            command.add_argument("file", type=Path)
        elif name in ("problem", "fail"):
            command.add_argument("text")
        elif name == "environment":
            command.add_argument("pairs", nargs="+")
    args = parser.parse_args()
    run = Run(args.out)
    if args.command == "begin":
        timed, defect = (args.cache, args.round), (args.build, args.attempt)
        if (None in timed) == (None in defect):
            parser.error("begin needs either --cache and --round, or --build and --attempt")
        return begin(run, args)
    if not run.state:
        sys.exit(f"{args.out} has no run")
    return {
        "mark": lambda: mark(run, args.phase, args.at),
        "tests": lambda: tests(run, args.file),
        "problem": lambda: problem(run, args.text),
        "fail": lambda: fail(run, args.text),
        "environment": lambda: environment(run, args.pairs),
        "finish": lambda: finish(run),
        "check": lambda: check(run),
    }[args.command]()


if __name__ == "__main__":
    main()
