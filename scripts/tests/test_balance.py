"""The balance helper judges recorded counts without hiding weak evidence."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "skills/game-design"


class BalanceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def check(self, data, previous=None, **env):
        path = self.root / "results.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        command = [sys.executable, "-B", str(SKILL / "scripts/check_balance.py"), str(path)]
        if previous is not None:
            earlier = self.root / "previous.json"
            earlier.write_text(json.dumps(previous), encoding="utf-8")
            command += ["--previous", str(earlier)]
        return subprocess.run(command, capture_output=True, encoding="utf-8", env={**os.environ, **env})

    @staticmethod
    def data(successes, trials, **fields):
        controls = fields.pop("controls", [{"id": "off", "observed": 0, "expected": [0, 0]}])
        fields = fields or {"target": [40, 60]}
        return {"version": 1, "controls": controls,
                "rates": [{"id": "level", "successes": successes, "trials": trials, **fields}]}

    def test_verdict_uses_the_whole_interval(self):
        # Wilson 95% intervals: 500/1000 is 46.9 to 53.1 and 590/1000 is 55.9 to 62.0.
        for successes, trials, code, verdict in (
                (500, 1000, 0, "PASS"), (590, 1000, 1, "UNDECIDED"), (610, 1000, 1, "UNDECIDED"),
                (5, 10, 1, "UNDECIDED"), (700, 1000, 1, "FAIL"), (0, 1000, 1, "FAIL")):
            with self.subTest(successes=successes, trials=trials):
                result = self.check(self.data(successes, trials))
                self.assertEqual(code, result.returncode, result.stderr)
                self.assertIn(f"{verdict} rate level", result.stdout)
        result = self.check(self.data(500, 1000))
        self.assertIn("50.00% (95% 46.91 to 53.09)", result.stdout)

    def test_advice_distinguishes_a_small_sample_from_a_value_on_the_edge(self):
        self.assertIn("about 97 trials", self.check(self.data(10, 20)).stdout)
        edge = self.check(self.data(610, 1000)).stdout
        self.assertIn("toward the middle", edge)
        self.assertNotIn("trials per version", edge)
        # Binary fractions leave a tiny margin when the value equals its limit.
        for limit in (self.data(29, 100, target=[20, 29]),
                      self.data(45, 100, change=[-5, 0], baseline={"successes": 50, "trials": 100})):
            self.assertNotIn("trials per version", self.check(limit).stdout)

    def test_unanimous_results_reach_the_end_of_the_scale(self):
        # Rounding used to put the upper end for 10/10 at 99.99999999999999%.
        none = {"successes": 0, "trials": 10}
        for data in (self.data(10, 10, target=[100, 100]), self.data(0, 10, target=[0, 0]),
                     self.data(10, 10, change=[100, 100], baseline=none),
                     self.data(10**20, 10**20, target=[100, 100])):
            with self.subTest(data=data):
                output = self.check(data).stdout
                self.assertIn("UNDECIDED rate level", output)
                self.assertIn("as a control beside other rates", output)
                self.assertIn("separate deterministic test", output)
        self.assertIn("FAIL rate level", self.check(self.data(9, 10, target=[100, 100])).stdout)
        for successes, target in ((10, [90, 100]), (0, [0, 10])):
            with self.subTest(successes=successes):
                self.assertIn("Collect more trials", self.check(self.data(successes, 10, target=target)).stdout)
                self.assertEqual(0, self.check(self.data(successes * 10, 100, target=target)).returncode)

    def test_change_compares_with_the_baseline(self):
        baseline = {"successes": 560, "trials": 1000}
        for successes, change, code, verdict in (
                (500, [-12, 0], 0, "PASS"), (500, [-5, 0], 1, "UNDECIDED"), (560, [-20, -10], 1, "FAIL")):
            with self.subTest(successes=successes, change=change):
                result = self.check(self.data(successes, 1000, baseline=baseline, change=change))
                self.assertEqual(code, result.returncode, result.stderr)
                self.assertIn(f"{verdict} rate level", result.stdout)
        # Newcombe's published example: 56/70 against 48/80 gives 5.24 to 33.39 points.
        result = self.check(self.data(56, 70, baseline={"successes": 48, "trials": 80}, change=[0, 40]))
        self.assertIn("20.00 points (95% 5.24 to 33.39)", result.stdout)
        self.assertIn("56/70", result.stdout)
        self.assertIn("48/80", result.stdout)

    def test_boundary_rounding_does_not_hide_why_the_interval_crosses(self):
        result = self.check(self.data(500, 1000, target=[46.91, 60]))
        self.assertIn("UNDECIDED rate level", result.stdout)
        self.assertIn("500/1000", result.stdout)
        low = re.search(r"95% ([0-9.]+) to", result.stdout)[1]
        self.assertLess(float(low), 46.91)

    def test_interval_notes_do_not_change_verdicts(self):
        for count in (1, 99):
            with self.subTest(successes=count):
                result = self.check(self.data(count, 100, target=[0, 100]))
                self.assertEqual(0, result.returncode)
                self.assertRegex(result.stdout, r"NOTE .*level.*sparse.*95%.*per row")
        data = self.data(500, 1000)
        data["rates"] = [dict(data["rates"][0], id=str(i)) for i in range(10)]
        result = self.check(data)
        self.assertEqual(0, result.returncode)
        self.assertRegex(result.stdout, r"NOTE .*95%.*per row")

    def test_changed_baseline_is_noted_without_rejecting_the_run(self):
        current = self.data(500, 1000, baseline={"successes": 560, "trials": 1000}, change=[-12, 0])
        previous = self.data(490, 1000, baseline={"successes": 550, "trials": 1000}, change=[-12, 0])
        result = self.check(current, previous=previous)
        self.assertEqual(0, result.returncode)
        self.assertRegex(result.stdout, r"NOTE .*level.*baseline.*550/1000.*560/1000")
        self.assertNotIn("NOTE", self.check(current, previous=current).stdout)

    def test_bom_and_non_ascii_ids_on_legacy_console(self):
        data = self.data(500, 1000)
        data["rates"][0]["id"] = "레벨"
        for prefix in ("\ufeff", ""):
            with self.subTest(bom=bool(prefix)):
                result = self.check(prefix + json.dumps(data), PYTHONIOENCODING="ascii")
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn("PASS rate", result.stdout)

    def test_rejects_duplicate_keys_and_oversize_integers(self):
        text = json.dumps(self.data(500, 1000))
        for invalid, reason in ((text.replace('"successes":', '"successes": 1, "successes":'), "duplicate"),
                                (text.replace("1000", "1" * 250), "integer"),
                                (text.replace("1000", "1" * 5000), "integer")):
            with self.subTest(reason=reason, length=len(invalid)):
                result = self.check(invalid)
                self.assertEqual(2, result.returncode)
                self.assertIn("INVALID", result.stderr)
                self.assertIn(reason, result.stderr.lower())
                self.assertNotIn("Traceback", result.stderr)

    def test_failed_control_blocks_every_rate(self):
        result = self.check(self.data(500, 1000, target=[40, 60],
                                      controls=[{"id": "off", "observed": 1.9, "expected": [0, 0]}]))
        self.assertEqual(1, result.returncode)
        self.assertIn("FAIL control off", result.stdout)
        self.assertIn("NOT JUDGED rate level", result.stdout)
        self.assertNotIn("PASS rate", result.stdout)
        result = self.check(self.data(500, 1000, target=[40, 60], controls=[]))
        self.assertIn("instrument is unverified", result.stdout)

    def test_earlier_expectations_cannot_be_widened_or_dropped(self):
        old = self.data(610, 1000)
        same = self.check(self.data(500, 1000), previous=old)
        self.assertEqual(0, same.returncode, same.stderr)
        self.assertEqual(2, self.check(self.data(610, 1000, target=[40, 70]), previous=old).returncode)
        self.assertEqual(2, self.check(self.data(500, 1000, target=[40, 60], controls=[]), previous=old).returncode)
        renamed = self.data(500, 1000)
        renamed["rates"][0]["id"] = "other"
        result = self.check(renamed, previous=old)
        self.assertEqual(2, result.returncode)
        self.assertIn("Missing earlier entry", result.stderr)
        plan = {"version": 1, "controls": [{"id": "off", "expected": [0, 0]}],
                "rates": [{"id": "level", "target": [40, 60]}]}
        self.assertEqual(0, self.check(self.data(500, 1000), previous=plan).returncode)
        self.assertEqual(2, self.check(self.data(500, 1000, target=[30, 60]), previous=plan).returncode)

    def test_rejects_invalid_input(self):
        good = self.data(5, 10)
        cases = [
            "[]", "{", '{"version": 1, "rates": []}', json.dumps({**good, "version": True}),
            json.dumps({**good, "rates": good["rates"] * 2}),
            '{"version":1,"rates":[{"id":"a","successes":1,"trials":2,"target":[0,NaN]}]}',
            self.data(11, 10), self.data(0, 0), self.data(True, 10), self.data(1.5, 10),
            self.data(5, 10, target=[60, 40]), self.data(5, 10, target=[0, 101]),
            self.data(5, 10, change=[-5, 5]),
            self.data(5, 10, target=[0, 90], change=[-5, 5], baseline={"successes": 5, "trials": 10}),
            self.data(5, 10, target=[0, 90], baseline={"successes": 5, "trials": 10}),
        ]
        for case in cases:
            with self.subTest(case=case):
                result = self.check(case)
                self.assertEqual(2, result.returncode, result.stdout)
                self.assertIn("INVALID", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_documented_example_runs(self):
        guide = (SKILL / "references/balance-tuning.md").read_text(encoding="utf-8")
        example = re.search(r"```json\n(.*?)```", guide, re.DOTALL)[1]
        result = self.check(example)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
