import copy
import tempfile
import unittest
from pathlib import Path

import results
from samples import defect, timed


def paths(value, prefix=()):
    """The path of every key in a nested object."""
    for key, item in value.items():
        yield *prefix, key
        if isinstance(item, dict) and key not in ("versions",):
            yield from paths(item, (*prefix, key))


class FormatTest(unittest.TestCase):
    def test_complete_results_are_accepted(self):
        for device in results.DEVICES:
            self.assertEqual([], results.validate(timed(device)))
            self.assertEqual([], results.validate(defect(device, "working")))

    def test_any_missing_field_is_rejected(self):
        example = timed("apksim")
        for path in paths(example):
            broken = copy.deepcopy(example)
            parent = broken
            for key in path[:-1]:
                parent = parent[key]
            del parent[path[-1]]
            # A test's own name is data, not a field.
            if path[-1].startswith("a.B#"):
                continue
            self.assertTrue(results.validate(broken), f"accepted without {path}")

    def test_unknown_values_are_rejected(self):
        self.assertTrue(results.validate(timed(cache="lukewarm")))
        self.assertTrue(results.validate(timed() | {"round": "1"}))
        self.assertTrue(results.validate(timed(extra=1)))

    def test_not_applicable_is_not_zero_or_missing(self):
        example = timed("apksim")
        self.assertEqual("not applicable", example["phases"]["installation"])
        example["phases"]["installation"] = None
        self.assertIn("installation time", results.validate(example)[0])

    def test_failed_run_keeps_what_it_has(self):
        failed = timed(status="failed", problems=["the emulator did not start"], tests=None)
        failed["tests"] = None
        failed["phases"]["tests"] = None
        self.assertEqual([], results.validate(failed))

    def test_valid_run_needs_every_measurement(self):
        self.assertTrue(results.validate(timed(resources=None)))
        self.assertTrue(results.validate(timed(problems=["the snapshot did not load"])))
        self.assertTrue(results.validate(timed(status="invalid")))


def status(name, *codes):
    return "".join(
        f"INSTRUMENTATION_STATUS: class=a.B\r\nINSTRUMENTATION_STATUS: test={name}\r\nINSTRUMENTATION_STATUS_CODE: {code}\r\n"
        for code in codes
    )


class OutputTest(unittest.TestCase):
    def outcomes(self, tests):
        return {name: test["outcome"] for name, test in tests.items()}

    def test_instrumentation_outcomes(self):
        output = status("ok", 1, 0) + status("bad", 1, -2) + status("ignored", 1, -3) + status("assumed", 1, -4)
        tests, problem = results.read_instrumentation(output + "INSTRUMENTATION_CODE: -1\r\n")
        self.assertIsNone(problem)
        self.assertEqual(
            {"a.B#ok": "passed", "a.B#bad": "failed", "a.B#ignored": "skipped", "a.B#assumed": "skipped"},
            self.outcomes(tests),
        )

    def test_app_crash_fails_the_running_test(self):
        tests, problem = results.read_instrumentation(status("ok", 1, 0) + status("bad", 1) + "INSTRUMENTATION_CODE: 0\n")
        self.assertEqual({"a.B#ok": "passed", "a.B#bad": "failed"}, self.outcomes(tests))
        self.assertIn("crashed", problem)

    def test_lost_device_does_not_fail_the_running_test(self):
        tests, problem = results.read_instrumentation(status("ok", 1, 0) + status("unknown", 1))
        self.assertEqual({"a.B#ok": "passed"}, self.outcomes(tests))
        self.assertIn("did not finish", problem)

    def test_no_tests_is_a_problem(self):
        self.assertEqual(({}, "no tests ran"), results.read_instrumentation("INSTRUMENTATION_CODE: -1"))

    def test_junit_outcomes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "tests.xml")
            path.write_text(
                '<testsuite><properties><property name="apksim.run.first_test_seconds" value="0.4"/></properties>'
                '<testcase classname="a.B" name="ok" time="1.5"/>'
                '<testcase classname="a.B" name="bad" time="0"><failure/></testcase>'
                '<testcase classname="a.B" name="ignored"><skipped/></testcase></testsuite>'
            )
            tests, problem, before = results.read_junit(path)
        self.assertEqual({"a.B#ok": "passed", "a.B#bad": "failed", "a.B#ignored": "skipped"}, self.outcomes(tests))
        self.assertEqual((None, 0.4, 1.5), (problem, before, tests["a.B#ok"]["seconds"]))


if __name__ == "__main__":
    unittest.main()
