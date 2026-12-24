import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

import collect
import report
import samples

DEFECTS = list(json.loads((report.BENCHMARK / "defects/defects.json").read_text()))
ONE = "a.B#one"
NO_LOSS = "no reliability loss found, based on at least 10 valid runs of each configuration and 3 defects"


class ReportTest(unittest.TestCase):
    """Each test changes something in a benchmark where ApkSim is faster and just as reliable."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.runs, self.origin = {}, None
        for number in range(1, 11):
            wobble = number % 3
            for device, cache, lengths in (
                ("emulator", "cold", (40, 20, 1, 12)), ("emulator", "warm", (15, 5, 1, 12)),
                ("apksim", "cold", (20, 1, 0, 2)), ("apksim", "warm", (10, 1, 0, 2)),
            ):
                run = samples.timed(device, cache, number, (lengths[0] + wobble, *lengths[1:]))
                run["resources"]["peak_memory_mb"] = (4000.0 if device == "emulator" else 900.0) + wobble
                run["resources"]["cpu_seconds"] = (90.0 if device == "emulator" else 10.0) + wobble
                self.runs[device, cache, number] = run
        self.defects = {(d, "working", 1): samples.defect(d, "working") for d in ("emulator", "apksim")}
        for defect in DEFECTS:
            for device in ("emulator", "apksim"):
                self.tries(device, defect, [True])

    def tries(self, device, defect, caught):
        """Sets whether each run of a defect catches it. None is a run that fails before its tests."""
        for key in [key for key in self.defects if key[:2] == (device, defect)]:
            del self.defects[key]
        for number, catches in enumerate(caught, 1):
            run = samples.defect(device, defect, [ONE] if catches else [], number)
            if catches is None:
                run |= {"tests": None, "status": "failed", "problems": ["the emulator did not start"]}
            self.defects[device, defect, number] = run

    def fail(self, device, cache, count):
        for number in range(1, count + 1):
            self.runs[device, cache, number]["tests"][ONE]["outcome"] = "failed"

    def report(self):
        for folder in ("runs", "defects"):
            (self.folder / folder).mkdir(exist_ok=True)
        builds = {"working": {"build_seconds": 60.0}}
        (self.folder / "benchmark.json").write_text(json.dumps({"rounds": 10, "origin": self.origin, "commit": "abcdef123456", "builds": builds}))
        for name, runs in (("runs", self.runs), ("defects", self.defects)):
            for key, run in runs.items():
                (self.folder / name / ("-".join(map(str, key)) + ".json")).write_text(json.dumps(run))
        return report.write_report(self.folder)

    def verdict(self):
        """The verdict section: the cold and warm answers on time, memory and CPU, and the rest of the text."""
        section = self.report().split("## Verdict\n\n")[1].split("\n\n## ")[0]
        rows = [line.strip("| ").split(" | ") for line in section.split("\n") if line.startswith("| Did")]
        return {(row[0].split()[-2] if "use" in row[0] else "time", cache): cell
                for row in rows for cache, cell in zip(("cold", "warm"), row[1:])}, section

    def test_no_loss_found_states_its_limit(self):
        answers, section = self.verdict()
        for answer in answers.values():
            self.assertTrue(answer.startswith("**Reduced.** ApkSim is better"), answer)
        self.assertIn(NO_LOSS, section)
        self.assertIn("fails up to 26% of the time", section)
        self.assertIn("does not show that ApkSim is as reliable", section)

    def test_faster_but_less_reliable(self):
        self.tries("apksim", DEFECTS[0], [False] * 3)
        self.tries("emulator", DEFECTS[0], [True] * 3)
        answers, section = self.verdict()
        self.assertIn("**Reduced.** ApkSim is better: 50.0 s less (68%)", answers["time", "cold"])
        self.assertIn("a reliability loss was found", section)
        self.assertIn("is missed on ApkSim (caught in 0 of 3 runs)", section)

    def test_no_clear_difference(self):
        for number in range(1, 11):
            for device in ("emulator", "apksim"):
                self.runs[device, "warm", number]["job"]["seconds"] = 30.0 + (number * (3 if device == "emulator" else 7)) % 10
        answers, _ = self.verdict()
        self.assertIn("**No clear difference.**", answers["time", "warm"])
        self.assertIn("**Reduced.**", answers["time", "cold"])

    def test_cold_and_warm_can_differ(self):
        for number in range(1, 11):
            self.runs["apksim", "warm", number]["job"]["seconds"] = 100.0 + number
        answers, _ = self.verdict()
        self.assertIn("**Reduced.**", answers["time", "cold"])
        self.assertIn("**Increased.** The emulator is better: ApkSim needs", answers["time", "warm"])

    def test_not_enough_warm_runs(self):
        for number in range(3, 11):
            self.runs["apksim", "warm", number] |= {"status": "invalid", "problems": ["the warm cache is missing"]}
        answers, section = self.verdict()
        self.assertEqual("**Not enough data**", answers["time", "warm"])
        self.assertEqual("**Not enough data**", answers["memory", "warm"])
        self.assertIn("**Reduced.**", answers["time", "cold"])
        self.assertIn("**Reliability: not enough data.**", section)

    def test_loss_is_reported_without_enough_data(self):
        for number in range(3, 11):
            self.runs["apksim", "warm", number] |= {"status": "invalid", "problems": ["the warm cache is missing"]}
        self.fail("apksim", "warm", 2)
        self.assertIn("a reliability loss was found", self.verdict()[1])

    def test_flaky_only_on_the_emulator(self):
        self.fail("emulator", "cold", 1)
        text = self.report()
        self.assertIn(NO_LOSS, text)
        self.assertIn("`B#one` flaky on the emulator (cold: failed 1 of 10 on the emulator and 0 of 10 on ApkSim", text)

    def test_inconsistent_defect(self):
        self.tries("apksim", DEFECTS[1], [False, True, False])
        self.tries("emulator", DEFECTS[1], [True] * 3)
        text = self.report()
        self.assertIn("a reliability loss was found", text)
        self.assertIn("is inconsistent on ApkSim (caught in 1 of 3 runs)", text)

    def test_defect_the_emulator_misses_is_no_evidence(self):
        self.tries("emulator", DEFECTS[2], [False] * 3)
        self.tries("apksim", DEFECTS[2], [False] * 3)
        text = self.report()
        self.assertIn("and 2 defects that the emulator detects", text)
        self.assertIn("is missed on the emulator (caught in 0 of 3 runs), so it says nothing", text)

    def test_inconclusive_defect_is_not_enough_data(self):
        self.tries("emulator", DEFECTS[0], [None] * 3)
        self.tries("apksim", DEFECTS[0], [True] * 3)
        text = self.report()
        self.assertIn("**Reliability: not enough data.**", text)
        self.assertIn("the emulator did not start", text)

    def test_failed_invalid_and_missing_runs_are_listed(self):
        self.runs["emulator", "warm", 4] |= {"status": "invalid", "problems": ["the emulator did not load its snapshot"]}
        self.runs["apksim", "cold", 2] |= {"status": "failed", "problems": ["not recorded: tests"], "tests": None}
        del self.runs["emulator", "cold", 9]
        text = self.report()
        self.assertIn("37 of 40 timed runs were valid", text)
        self.assertIn("| Emulator, warm | Round 4 | Invalid | the emulator did not load its snapshot |", text)
        self.assertIn("| ApkSim, cold | Round 2 | Failed | not recorded: tests |", text)
        self.assertIn("| Emulator, cold | Round 9 | Missing | the job left no result |", text)

    def test_mixed_emulator_versions_give_no_verdict(self):
        self.runs["emulator", "cold", 7]["environment"]["versions"]["emulator"] = "37.4.5"
        answers, section = self.verdict()
        self.assertEqual({}, answers)
        self.assertIn("This benchmark is invalid, so there is no verdict", section)
        self.assertIn("2 different emulator versions: 37.3.10, 37.4.5", section)
        self.assertNotIn("eliability", section)

    def test_test_failure_does_not_make_a_run_invalid(self):
        self.fail("apksim", "cold", 1)
        text = self.report()
        self.assertIn("40 of 40 timed runs were valid", text)
        self.assertIn("`B#one` flaky only on ApkSim, cold: failed 1 of 10", text)

    def test_bottlenecks_and_limitations(self):
        text = self.report()
        self.assertRegex(text, r"\| Emulator, cold \| 41\.0 s \(55%\) \| 20\.0 s \(27%\) \| 1\.0 s \(1%\) \| 12\.0 s \(16%\) \| Setup \|")
        self.assertRegex(text, r"\| ApkSim, warm \| 11\.0 s .* \| Not applicable \| 2\.0 s .* \| Setup \|")
        for limit in ("small app", "Simulated clock", "Debug build only", "Features this app does not use"):
            self.assertIn(limit, text)

    def test_origin_is_linked(self):
        self.assertIn("not produced by GitHub Actions", self.report())
        environment = {
            "GITHUB_ACTIONS": "true", "GITHUB_SERVER_URL": "https://github.com", "GITHUB_REPOSITORY": "me/app",
            "GITHUB_RUN_ID": "12", "GITHUB_RUN_ATTEMPT": "1",
        }
        with mock.patch.dict("os.environ", environment):
            self.origin = collect.origin()
        text = self.report()
        self.assertIn("(https://github.com/me/app/actions/runs/12/attempts/1)", text)
        self.assertIn("[`abcdef1`](https://github.com/me/app/tree/abcdef123456)", text)
        self.assertNotIn("not produced by GitHub", text)

    def test_same_results_give_the_same_report(self):
        first = self.report()
        for _ in range(2):
            subprocess.run([sys.executable, report.__file__, self.folder], check=True, capture_output=True)
            self.assertEqual(first, (self.folder / "report.md").read_text())


if __name__ == "__main__":
    unittest.main()
