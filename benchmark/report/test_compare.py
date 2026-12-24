import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

import compare
import samples
from compare import MINIMUM_RUNS, NO_DIFFERENCE, NOT_ENOUGH, REDUCED, INCREASED

ONE = "a.B#one"


def group(failures=0, runs=10, other=None):
    """Runs of one configuration in which test one fails [failures] times, or has the outcome [other]."""
    tests = lambda i: {"a.B#two": "passed"} | (
        {} if other == "absent" else {ONE: other or ("failed" if i < failures else "passed")}
    )
    return [samples.timed(number=i + 1, tests=tests(i)) for i in range(runs)]


def compared(**groups):
    """Reasons for losses and notes about test one. Groups that are not given always pass."""
    runs = {
        (device, cache): groups.get(f"{device}_{cache}", group())
        for device in ("emulator", "apksim") for cache in ("cold", "warm")
    }
    losses, notes = compare.compare_tests(runs)
    assert all(test == ONE for test, _ in losses + notes)
    return [reason for _, reason in losses], [reason for _, reason in notes]


class NumbersTest(unittest.TestCase):
    def test_median_and_quartiles(self):
        self.assertEqual((2, 3, 4), compare.quartiles([5, 1, 3, 2, 4]))
        self.assertEqual((7, 7, 7), compare.quartiles([7]))

    def test_clear_differences(self):
        fast, slow = [10, 11, 12, 11, 10] * 2, [50, 52, 51, 53, 50] * 2
        verdict, difference, (low, high) = compare.compare(fast, slow)
        self.assertEqual((REDUCED, -40), (verdict, difference))
        self.assertTrue(low <= -40 <= high < 0)
        self.assertEqual(INCREASED, compare.compare(slow, fast)[0])

    def test_interval_with_zero_is_no_clear_difference(self):
        self.assertEqual(NO_DIFFERENCE, compare.compare([10, 20] * 5, [11, 19] * 5)[0])

    def test_needs_eight_runs_of_both(self):
        self.assertEqual(NOT_ENOUGH, compare.compare([1] * 7, [9] * 10)[0])
        self.assertEqual(NOT_ENOUGH, compare.compare([1] * 10, [9] * 7)[0])
        self.assertEqual(REDUCED, compare.compare([1] * 8, [9] * 8)[0])

    def test_interval_is_repeatable(self):
        values = [random.Random(2).gauss(10, 2) for _ in range(10)]
        self.assertEqual(compare.interval(values, [9.0] * 10), compare.interval(values, [9.0] * 10))

    def test_interval_covers_the_true_difference(self):
        # Two samples of the same distribution, so the true difference is 0. The bootstrap is only
        # approximate for so few runs, but it must not be far from 95%.
        source, trials, covered = random.Random(3), 100, 0
        original, compare.RESAMPLES = compare.RESAMPLES, 400
        try:
            for _ in range(trials):
                low, high = compare.interval(*([source.gauss(20, 3) for _ in range(10)] for _ in range(2)))
                covered += low <= 0 <= high
        finally:
            compare.RESAMPLES = original
        self.assertGreaterEqual(covered / trials, 0.9)

    def test_unnoticed_failure_rate(self):
        self.assertAlmostEqual(0.26, compare.unnoticed_failure_rate(10), places=2)
        self.assertAlmostEqual(0.31, compare.unnoticed_failure_rate(MINIMUM_RUNS), places=2)


class TestsTest(unittest.TestCase):
    def test_agreement(self):
        self.assertEqual(([], []), compared())

    def test_disagreement(self):
        losses, _ = compared(apksim_warm=group(10))
        self.assertEqual(["disagrees, warm: always passes on the emulator and always fails on ApkSim"], losses)
        losses, _ = compared(emulator_cold=group(10))
        self.assertEqual(["disagrees, cold: always passes on ApkSim and always fails on the emulator"], losses)

    def test_failing_everywhere_is_not_a_loss(self):
        losses, notes = compared(emulator_cold=group(10), apksim_cold=group(10))
        self.assertEqual(([], ["always fails on both devices, cold"]), (losses, notes))

    def test_absent_and_skipped(self):
        self.assertIn("absent in 10 of 10", compared(apksim_cold=group(other="absent"))[0][0])
        self.assertIn("skipped in 10 of 10", compared(apksim_cold=group(other="skipped"))[0][0])
        losses, notes = compared(emulator_cold=group(other="skipped"), apksim_cold=group(other="skipped"))
        self.assertEqual(([], 1), (losses, len(notes)))

    def test_flaky_only_on_apksim(self):
        self.assertEqual(["flaky only on ApkSim, cold: failed 1 of 10"], compared(apksim_cold=group(1))[0])

    def test_flaky_only_on_the_emulator(self):
        losses, notes = compared(emulator_cold=group(1))
        self.assertEqual([], losses)
        self.assertIn("cold: failed 1 of 10 on the emulator and 0 of 10 on ApkSim", notes[0])

    def test_flaky_on_the_emulator_and_worse_on_apksim(self):
        for failures, loses in ((5, False), (6, True), (9, True)):
            losses, notes = compared(emulator_cold=group(1), apksim_cold=group(failures))
            self.assertEqual(loses, bool(losses), f"{failures} of 10")
            self.assertTrue(notes)

    def test_clock_effect_uses_only_the_two_extra_runs(self):
        runs = [samples.timed("apksim", number=n, seconds=(100 * n, 1, 1, 1)) for n in (1, 2, 3)]
        runs[2]["clock"]["real"]["seconds"] = 9.0
        self.assertEqual((2.0, 6.0, 4.0, 3), compare.clock_effect(runs))
        self.assertIsNone(compare.clock_effect([samples.timed("apksim", clock=None)]))


if __name__ == "__main__":
    unittest.main()
