"""Runs a process with known use through the phase timer and the sampler. Needs Linux."""
import hashlib
import json
import resource
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RUN = Path(__file__).with_name("run.py")
MEMORY_MB = 400
# Keeps one CPU busy for 1.5 seconds, and holds the memory for 0.3 seconds in the middle.
LOAD = f"""
import time
start = time.monotonic()
while time.monotonic() - start < 0.6: pass
block = bytearray(b"x") * ({MEMORY_MB} << 20)
held = time.monotonic()
while time.monotonic() - held < 0.3: pass
del block
while time.monotonic() - start < 1.5: pass
"""
OUTPUT = (
    "INSTRUMENTATION_STATUS: class=a.B\nINSTRUMENTATION_STATUS: test=one\nINSTRUMENTATION_STATUS_CODE: 0\n"
    "INSTRUMENTATION_CODE: -1\n"
)


def run(*arguments, **options):
    return subprocess.run([sys.executable, RUN, *map(str, arguments)], capture_output=True, text=True, **options)


def builds(folder):
    build = folder / "builds"
    (build / "working").mkdir(parents=True)
    checksums = {}
    for apk in ("app", "test"):
        (build / f"working/{apk}.apk").write_text(apk)
        checksums[f"{apk}_sha256"] = hashlib.sha256(apk.encode()).hexdigest()
    (build / "builds.json").write_text(json.dumps({"commit": "abc", "builds": {"working": checksums}}))
    return build


class RunTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.out = self.folder / "out"
        self.builds = builds(self.folder)

    def begin(self):
        return run("begin", self.out, "--device", "emulator", "--cache", "cold", "--round", 1, "--builds", self.builds)

    def result(self):
        return json.loads((self.out / "result.json").read_text())

    @unittest.skipUnless(Path("/proc/stat").exists(), "the sampler needs Linux")
    def test_known_load_is_measured_within_15_percent(self):
        self.begin().check_returncode()
        for phase in ("setup", "device_start", "installation"):
            run("mark", self.out, phase).check_returncode()
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.time()
        subprocess.run([sys.executable, "-c", LOAD], check=True)
        seconds = time.time() - start
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
        (self.out / "output.txt").write_text(OUTPUT)
        run("tests", self.out, self.out / "output.txt").check_returncode()
        run("finish", self.out).check_returncode()

        result = self.result()
        resources = result["resources"]
        print(f"\nexpected {seconds:.2f} s, {cpu:.2f} CPU s, {MEMORY_MB} MB; "
              f"measured {result['phases']['tests']['seconds']} s, {resources}")
        self.assertEqual("valid", result["status"], result["problems"])
        self.assertAlmostEqual(seconds, result["phases"]["tests"]["seconds"], delta=0.15 * seconds)
        self.assertAlmostEqual(cpu, resources["cpu_seconds"], delta=0.15 * cpu)
        self.assertAlmostEqual(MEMORY_MB, resources["peak_memory_mb"], delta=0.15 * MEMORY_MB)
        self.assertGreaterEqual(resources["samples_per_second"], 10)

    def test_changed_apk_fails_before_any_test(self):
        (self.builds / "working/app.apk").write_text("changed")
        self.assertNotEqual(0, self.begin().returncode)
        result = self.result()
        self.assertEqual("failed", result["status"])
        self.assertIn("checksum", result["problems"][0])
        self.assertIsNone(result["tests"])

    def test_unfinished_run_keeps_its_measurements(self):
        self.begin().check_returncode()
        run("mark", self.out, "setup").check_returncode()
        run("fail", self.out, "the emulator did not start").check_returncode()
        run("finish", self.out).check_returncode()
        result = self.result()
        self.assertEqual("failed", result["status"])
        self.assertIsNotNone(result["phases"]["setup"])
        self.assertIsNone(result["phases"]["device_start"])

    def test_unmet_condition_is_invalid_and_not_failed(self):
        self.begin().check_returncode()
        run("problem", self.out, "the warm cache is missing").check_returncode()
        run("finish", self.out).check_returncode()
        self.assertEqual("invalid", self.result()["status"])

    def test_run_that_was_cut_short_has_failed(self):
        self.begin().check_returncode()
        run("finish", self.out).check_returncode()
        self.assertEqual("failed", self.result()["status"])


if __name__ == "__main__":
    unittest.main()
