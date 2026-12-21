"""Check the shipped decision path and the independent response grader."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
EVALUATOR = ROOT / "scripts/evaluate_routing.py"
ROUTER = ROOT / "skills/game-router/scripts/route.py"


class RoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads((ROOT / "evals/routing.json").read_text(encoding="utf-8"))
        cls.answers = [{"id": case["id"], **case["expected"]} for case in cls.cases]

    def evaluate(self, *args, answers=None, status=0):
        result = subprocess.run(
            [sys.executable, "-B", str(EVALUATOR), *args],
            env={**os.environ, "PYTHONIOENCODING": "ascii"},
            input=json.dumps(answers) if answers is not None else None,
            encoding="utf-8", capture_output=True,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_packaged_policy(self):
        output = self.evaluate()
        self.assertIn("r31", output)
        count = sum(case["input"] is not None for case in self.cases)
        self.assertIn(f"Matched {count}/{count}", output)

    def test_ambiguous_project_requires_resolution_in_agent_answers(self):
        # The same engine, runtime and task apply to both games.
        selected = next(a for a in self.answers if a["id"] == "r32")
        premature = [dict(selected, id="r31") if a["id"] == "r31" else a for a in self.answers]
        self.assertIn("FAIL r31", self.evaluate("--answers", "-", answers=premature, status=1))

    def test_blind_export_and_out_of_order_answers(self):
        batch = json.loads(self.evaluate("--prompts"))
        self.assertEqual(batch["skill"], (ROUTER.parents[1] / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(batch["requests"], [{"id": c["id"], "prompt": c["prompt"]} for c in self.cases])
        self.evaluate("--answers", "-", answers=self.answers[::-1])

    def test_incorrect_or_incomplete_batch_fails(self):
        combo = next(answer for answer in self.answers if len(answer["skills"]) > 1)
        for field, value in (("intent", "advice"), ("route", "director"), ("skills", combo["skills"][::-1])):
            with self.subTest(field=field):
                wrong = [dict(a, **{field: value}) if a is combo else a for a in self.answers]
                self.assertIn("FAIL " + combo["id"], self.evaluate("--answers", "-", answers=wrong, status=1))
        self.assertIn("FAIL", self.evaluate("--answers", "-", answers=self.answers[:-1], status=1))
        extra = self.answers + [dict(combo, id="unexpected")]
        self.assertIn("Unexpected IDs", self.evaluate("--answers", "-", answers=extra, status=1))
        duplicate = self.answers + [combo]
        self.assertIn("duplicate", self.evaluate("--answers", "-", answers=duplicate, status=2))

    def test_playtest_cannot_request_edit_specialists(self):
        result = subprocess.run(
            [sys.executable, "-B", str(ROUTER), "--intent", "playtest", "--focus", "debug"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--focus", result.stderr)
