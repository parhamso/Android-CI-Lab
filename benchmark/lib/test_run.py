"""Runs a process with known use through the phase timer and the sampler. Needs Linux."""
import hashlib
import json
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import sampler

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

    def measure(self, name, code):
        """Measures a process, and returns the result and the process's own seconds and CPU seconds."""
        self.out = self.folder / name
        self.begin().check_returncode()
        for phase in ("setup", "device_start", "installation"):
            run("mark", self.out, phase).check_returncode()
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.time()
        subprocess.run([sys.executable, "-c", code], check=True)
        seconds = time.time() - start
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        (self.out / "output.txt").write_text(OUTPUT)
        run("tests", self.out, self.out / "output.txt").check_returncode()
        run("finish", self.out).check_returncode()
        result = self.result()
        self.assertEqual("valid", result["status"], result["problems"])
        return result, seconds, after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime

    @unittest.skipUnless(Path("/proc/stat").exists(), "the sampler needs Linux")
    def test_known_load_is_measured_within_15_percent(self):
        # The sampler sees the whole machine, including this test's own commands and whatever else runs.
        # The same steps with an idle process show how much that is. The median ignores a short burst.
        cpu, memory = [], []
        for number in range(3):
            idle, _, idle_cpu = self.measure(f"idle-{number}", "import time; time.sleep(1.5)")
            busy, seconds, busy_cpu = self.measure(f"busy-{number}", LOAD)
            measured = busy["resources"]["cpu_seconds"] - idle["resources"]["cpu_seconds"]
            expected = busy_cpu - idle_cpu
            cpu.append(measured / expected)
            memory.append(busy["resources"]["peak_memory_mb"] / MEMORY_MB)
            resources = busy["resources"]
            print(f"\nexpected {seconds:.2f} s, {expected:.2f} CPU s, {MEMORY_MB} MB; measured "
                  f"{busy['phases']['tests']['seconds']} s, {measured:.2f} CPU s, {resources['peak_memory_mb']} MB")
            self.assertAlmostEqual(seconds, busy["phases"]["tests"]["seconds"], delta=0.15 * seconds)
            self.assertGreaterEqual(resources["samples_per_second"], 10)
        self.assertAlmostEqual(1, statistics.median(cpu), delta=0.15, msg=cpu)
        self.assertAlmostEqual(1, statistics.median(memory), delta=0.15, msg=memory)

    def test_freed_pages_in_cpu_lists_are_not_used_memory(self):
        (self.folder / "proc").mkdir()
        (self.folder / "proc/meminfo").write_text("MemTotal: 1024000 kB\nMemAvailable: 512000 kB\n")
        pages = 100 * 1024 ** 2 // os.sysconf("SC_PAGE_SIZE")
        (self.folder / "proc/zoneinfo").write_text("".join(
            f"    cpu: {cpu}\n              count:    {pages}\n              high:     9999\n" for cpu in range(2)
        ))
        self.assertEqual(300, sampler.used_memory_mb(self.folder))

    def test_downloads_are_counted_once(self):
        # As on GitHub's runners, where eth0 is the master of enP1s1.
        received = {"lo": 5, "eth0": 1000, "enP1s1": 990, "docker0": 40, "veth12ab": 40}
        (self.folder / "proc/net").mkdir(parents=True)
        lines = [f"{name}: {count} 1 0 0 0 0 0 0 7 1 0 0 0 0 0 0" for name, count in received.items()]
        (self.folder / "proc/net/dev").write_text("\n".join(["header", "header", *lines]))
        (self.folder / "sys/class/net/enP1s1/master").mkdir(parents=True)
        self.assertEqual(1000, sampler.downloaded_bytes(self.folder))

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
