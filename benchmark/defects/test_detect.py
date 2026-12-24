import unittest

import detect

PASS = {"tests": {"t#a": {"outcome": "passed"}, "t#b": {"outcome": "passed"}}, "status": "valid"}
CATCH = {"tests": {"t#a": {"outcome": "passed"}, "t#b": {"outcome": "failed"}}, "status": "valid"}
BROKEN = {"tests": None, "status": "failed"}
CUT_SHORT = {"tests": {"t#a": {"outcome": "passed"}}, "status": "invalid"}


class DetectTest(unittest.TestCase):
    def detect(self, emulator, apksim, working=PASS):
        """The verdicts when the defect's runs give these results in turn, and the runs that took place."""
        planned = {"emulator": iter(emulator), "apksim": iter(apksim)}
        runs = []

        def run(device, build, attempt):
            runs.append((device, build, attempt))
            return working if build == "working" else next(planned[device])

        found = detect.try_defects(["defect"], run)["defect"]
        self.assertEqual([], [*planned["emulator"], *planned["apksim"]], "planned runs that were not requested")
        return found["emulator"][0], found["apksim"][0], [r for r in runs if r[1] == "defect"]

    def test_detected_at_once_runs_once(self):
        emulator, apksim, runs = self.detect([CATCH], [CATCH])
        self.assertEqual(("detected", "detected"), (emulator, apksim))
        self.assertEqual([("emulator", "defect", 1), ("apksim", "defect", 1)], runs)

    def test_miss_on_either_device_repeats_on_both(self):
        self.assertEqual(("detected", "missed"), self.detect([CATCH] * 3, [PASS] * 3)[:2])
        emulator, apksim, runs = self.detect([PASS] * 3, [CATCH] * 3)
        self.assertEqual(("missed", "detected"), (emulator, apksim))
        self.assertEqual([(d, "defect", n) for n in (1, 2, 3) for d in ("emulator", "apksim")], runs)

    def test_inconclusive_run_repeats_on_both(self):
        self.assertEqual(("detected", "detected"), self.detect([CATCH] * 3, [BROKEN, CATCH, CATCH])[:2])
        self.assertEqual(("inconclusive", "detected"), self.detect([BROKEN] * 3, [CATCH] * 3)[:2])

    def test_caught_only_sometimes_is_inconsistent(self):
        self.assertEqual(("detected", "inconsistent"), self.detect([CATCH] * 3, [PASS, CATCH, PASS])[:2])
        self.assertEqual("inconsistent", self.detect([CATCH] * 3, [BROKEN, CATCH, PASS])[1])

    def test_run_cut_short_without_a_failure_is_inconclusive(self):
        self.assertEqual("inconclusive", self.detect([CATCH] * 3, [CUT_SHORT] * 3)[1])

    def test_only_a_test_that_passes_on_the_working_build_counts(self):
        self.assertEqual(("missed", "missed"), self.detect([CATCH] * 3, [CATCH] * 3, working=CATCH)[:2])

    def test_nothing_counts_without_the_working_build(self):
        self.assertEqual(("inconclusive", "inconclusive"), self.detect([CATCH] * 3, [CATCH] * 3, working=BROKEN)[:2])


if __name__ == "__main__":
    unittest.main()
