"""Run the isolated game QA checker on synthetic reports, never a live game."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "skills/game-qa"
PNG = b"\x89PNG\r\n\x1a\n" + b"header fixture"
WEBM = b"\x1aE\xdf\xa3" + b"header fixture"


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


class GameQATests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="qa trial ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.installed = self.root / "skills/game-qa"
        shutil.copytree(SKILL, self.installed)
        self.path = self.root / "artifacts/qa.json"
        self.path.parent.mkdir()
        self.check = dict(id="retry", runtime="web", target="Chrome mobile", build="release",
                          kind="play", expected="retry restores control", url="HTTP://localhost:4188/Game/")
        self.plan = dict(version=1, runId="pass-1", revision="build 7", checks=[self.check])
        self.directory = self.path.parent / "pass-1/retry"

    def run_check(self, code=0, *args):
        write(self.path, self.plan)
        result = subprocess.run(
            [sys.executable, "-B", "-S", str(self.installed / "scripts/check_qa.py"), str(self.path), *args],
            cwd=self.root, capture_output=True, encoding="utf-8",
        )
        output = result.stdout + result.stderr
        self.assertNotIn("Traceback", output)
        self.assertEqual(code, result.returncode, output)
        return output

    def record(self, check, **changes):
        folder = self.path.parent / self.plan["runId"] / check["id"]
        folder.mkdir(parents=True, exist_ok=True)
        data = dict(runId=self.plan["runId"], revision=self.plan["revision"], check=check,
                    observed="recovered", status="pass", log="test.log", command="run test")
        (folder / "test.log").write_text("test output")
        if check["kind"] in ("play", "motion"):
            if check["runtime"] == "web":
                data["verifiedUrl"] = check["url"]
            if check["kind"] == "play":
                data.update(input="press retry", capture="retry state.png")
                payload = PNG
            else:
                data.update(capture="motion.webm")
                payload = WEBM
            (folder / data["capture"]).write_bytes(payload)
        write(folder / "result.json", {**data, **changes})

    def test_documented_plan_and_result(self):
        doc = (self.installed / "references/runtime-evidence.md").read_text(encoding="utf-8")
        self.plan, example = map(json.loads, re.findall(r"```json\n(.*?)\n```", doc, re.S))
        self.assertIn("Valid plan", self.run_check(0, "--plan-only"))
        folder = self.path.parent / "garden-17/bridge"
        folder.mkdir(parents=True)
        write(folder / "result.json", example)
        (folder / "browser.log").write_text("log")
        (folder / "planted.png").write_bytes(PNG)
        self.assertIn("1/3", self.run_check(1))

    def test_all_runtimes_and_claims(self):
        for runtime, kind in (("desktop", "build"), ("desktop", "motion"), ("simulator", "play"),
                              ("device", "play"), ("headless", "logic"), ("web", "motion")):
            item = dict(self.check, id=f"{runtime}-{kind}", runtime=runtime, target=runtime, kind=kind)
            if runtime != "web":
                del item["url"]
            self.plan["checks"].append(item)
        for check in self.plan["checks"]:
            self.record(check)
        self.assertIn("7/7", self.run_check())

    def test_replay_preserves_coverage_and_checks_new_evidence(self):
        baseline = self.root / "first plan.json"
        write(baseline, self.plan)
        args = ("--baseline-plan", baseline)
        self.assertIn("new runId", self.run_check(2, *args, "--plan-only"))
        retry = dict(self.check, url="HTTP://localhost:49211/Game/")
        extra = dict(self.check, id="other", expected="cancel keeps inventory")
        self.plan.update(runId="pass-2", revision="build 8", checks=[extra, retry])
        self.run_check(0, *args, "--plan-only")
        self.record(extra)
        self.assertIn("INVALID retry", self.run_check(1, *args))
        self.record(retry, verifiedUrl=self.check["url"])
        self.assertIn("verifiedUrl differs", self.run_check(1, *args))
        self.record(retry, status="not-run", observed="target unavailable")
        self.assertIn("NOT-RUN retry", self.run_check(1, *args))
        self.record(retry)
        self.assertIn("2/2", self.run_check(0, *args))

    def test_replay_rejects_dropped_or_changed_checks(self):
        baseline = self.root / "baseline.json"
        write(baseline, self.plan)
        args = ("--baseline-plan", baseline, "--plan-only")
        self.plan.update(runId="pass-2", checks=[dict(self.check, id="different")])
        self.assertIn("missing baseline check: retry", self.run_check(2, *args))
        for field, value in (("kind", "motion"), ("expected", "starts"), ("build", "development"),
                             ("target", "Chrome desktop"), ("url", "HTTP://localhost:4188/Game/?debug"),
                             ("url", "HTTP://localhost:49000/game/"), ("url", "HTTP://other:4188/Game/")):
            with self.subTest(field=field, value=value):
                self.plan["checks"] = [{**self.check, field: value}]
                self.assertIn("changed baseline check: retry", self.run_check(2, *args))
        write(baseline, dict(self.plan, checks=[]))
        self.assertIn("nonempty array", self.run_check(2, *args))

    def test_only_explicit_loopback_ports_can_change(self):
        baseline = self.root / "baseline.json"
        self.plan["runId"] = "pass-2"
        for host, code in (("localhost", 0), ("127.0.0.1", 0), ("[::1]", 0),
                           ("localhost.example", 2), ("example.org", 2)):
            with self.subTest(host=host):
                old = dict(self.check, url=f"http://{host}:4188/Game/?level=1#start")
                write(baseline, dict(self.plan, runId="pass-1", checks=[old]))
                self.check["url"] = old["url"].replace(":4188", ":49211")
                self.run_check(code, "--baseline-plan", baseline, "--plan-only")

    def test_custom_fields_match_by_json_type_and_value(self):
        baseline = self.root / "baseline.json"
        args = ("--baseline-plan", baseline, "--plan-only")
        for original, changed in (
            (1, True), (False, 0), (0.0, False), (True, 1.0), (1, 2),
            ([{"active": True}], [{"active": 1}]), ([1, 2], [2, 1]),
            ({"value": None}, {}), ("1", 1),
        ):
            with self.subTest(original=original, changed=changed):
                earlier = dict(self.check, settings={"checkpoint": original})
                write(baseline, dict(self.plan, runId="baseline", checks=[earlier]))
                self.check["settings"] = {"checkpoint": changed}
                self.assertIn("changed baseline check: retry", self.run_check(2, *args))
                self.record(earlier)
                self.assertIn("check differs from plan", self.run_check(1))

    def test_custom_numbers_preserve_value_across_json_encodings(self):
        baseline = self.root / "baseline.json"
        args = ("--baseline-plan", baseline, "--plan-only")
        self.check["settings"] = {"enabled": True, "checkpoint": 1}
        earlier = dict(self.check, settings={"checkpoint": "NUMBER", "enabled": True})
        write(baseline, dict(self.plan, runId="baseline", checks=[earlier]))
        self.record(earlier)
        report = self.directory / "result.json"
        # Keep the original number tokens intact until the checker reads them.
        originals = {p: p.read_text() for p in (baseline, report)}
        for number, matches in (("1.0", True), ("1e0", True), ("1.0000000000000001", False)):
            with self.subTest(number=number):
                for path, raw in originals.items():
                    path.write_text(raw.replace('"NUMBER"', number))
                if matches:
                    self.run_check(0, *args)
                    self.run_check()
                else:
                    self.assertIn("changed baseline check: retry", self.run_check(2, *args))
                    self.assertIn("check differs from plan", self.run_check(1))

    def test_missing_failed_and_blocked_targets_remain_visible(self):
        checks = self.plan["checks"]
        for key in ("missing", "broken", "blocked"):
            checks.append(dict(self.check, id=key))
        self.record(self.check)
        self.record(checks[2], status="fail", observed="crash on retry")
        self.record(checks[3], status="not-run", observed="browser missing")
        output = self.run_check(1)
        for part in ("PASS retry", "INVALID missing", "FAIL broken", "crash on retry",
                     "NOT-RUN blocked", "browser missing", "1/4"):
            self.assertIn(part, output)

    def test_wrong_identity_or_evidence_never_confirms_play(self):
        self.record(self.check)
        path = self.directory / "result.json"
        original = json.loads(path.read_text())
        for field, value in (("runId", "pass-0"), ("revision", "old"), ("status", "skipped"),
                             ("verifiedUrl", self.check["url"].lower()), ("input", ""), ("command", None),
                             ("observed", " "), ("log", "result.json"), ("capture", "test.log"),
                             ("capture", "../retry/retry state.png"), ("log", "absent.txt")):
            with self.subTest(field=field, value=value):
                write(path, {**original, field: value})
                self.assertIn("INVALID retry", self.run_check(1))
        for field, value in (("runtime", "simulator"), ("build", "development"), ("target", "Chrome desktop"),
                             ("id", "other"), ("kind", "logic"), ("expected", "starts")):
            with self.subTest(field=field):
                write(path, dict(original, check={**self.check, field: value}))
                self.assertIn("check differs", self.run_check(1))

    def test_still_cannot_cover_motion_or_empty_log(self):
        self.check["kind"] = "motion"
        self.record(self.check)
        (self.directory / "motion.webm").write_bytes(PNG)
        self.assertIn("motion capture", self.run_check(1))
        self.record(self.check)
        (self.directory / "test.log").write_bytes(b"")
        self.assertIn("empty", self.run_check(1))

    def test_still_image_container_is_not_mp4_motion(self):
        self.check["kind"] = "motion"
        self.record(self.check, capture="run.mp4")
        for brands in (b"avif" + bytes(4) + b"mif1avif", b"isom" + bytes(4) + b"avifmif1",
                       b"heic" + bytes(4) + b"mif1heic"):
            with self.subTest(brands=brands):
                (self.directory / "run.mp4").write_bytes(b"\0\0\0\x18ftyp" + brands)
                self.assertIn("motion capture", self.run_check(1))

    def test_web_motion_and_native_play_support_other_media_formats(self):
        self.check["kind"] = "motion"
        self.record(self.check, capture="run.mp4")
        (self.directory / "run.mp4").write_bytes(b"\x00\x00\x00\x18ftypisom" + bytes(12))
        self.run_check()
        del self.check["url"]
        self.check.update(runtime="desktop", kind="play", target="Windows player")
        self.record(self.check, capture="play.jpg")
        (self.directory / "play.jpg").write_bytes(b"\xff\xd8\xff" + bytes(16))
        self.run_check()

    def test_extended_ftyp_size_does_not_hide_still_brands(self):
        self.check["kind"] = "motion"
        self.record(self.check, capture="run.mp4")
        header = b"\0\0\0\x01ftyp" + (32).to_bytes(8, "big")
        for major, compatible, code in ((b"avif", b"isom", 1), (b"isom", b"avif", 1), (b"isom", b"mp42", 0)):
            with self.subTest(major=major, compatible=compatible):
                (self.directory / "run.mp4").write_bytes(header + major + bytes(4) + b"mp41" + compatible)
                self.run_check(code)

    def test_portable_result_directory_names(self):
        plan = self.plan
        for name in ("con", "prn", "aux", "nul", "com1", "com9", "lpt1", "lpt9"):
            cases = {"runId": dict(runId=name), "id": dict(checks=[dict(self.check, id=name)])}
            for field, change in cases.items():
                with self.subTest(field=field, name=name):
                    self.plan = {**plan, **change}
                    self.assertIn(f"invalid {field} '{name}'", self.run_check(2, "--plan-only"))

        self.plan = dict(plan, runId="aux-1", checks=[
            dict(self.check, id=name) for name in ("console", "com0", "com10", "lpt9_test")
        ])
        self.run_check(0, "--plan-only")

    def test_invalid_plans_and_duplicate_fields(self):
        plan = self.plan
        for number in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(number=number):
                self.plan = dict(plan, checks=[dict(self.check, checkpoint=number)])
                self.assertIn("invalid JSON number", self.run_check(2, "--plan-only"))
        for change in (dict(version=True), dict(runId="../escape"), dict(checks=[]),
                       dict(checks=[self.check, self.check]), dict(checks=[None])):
            with self.subTest(change=change):
                self.plan = {**plan, **change}
                self.run_check(2, "--plan-only")
        for change in (dict(runtime="headless"), dict(runtime="native"), dict(kind="qa"), dict(id=".."),
                       dict(url="file:///game"), dict(url="http://"), dict(url="http://host:bad/"),
                       dict(build="other")):
            with self.subTest(change=change):
                self.plan = dict(plan, checks=[{**self.check, **change}])
                self.run_check(2, "--plan-only")
        self.plan = plan
        self.record(self.check)
        path = self.directory / "result.json"
        path.write_text('{"status":"fail",' + path.read_text()[1:])
        self.assertIn("duplicate JSON key", self.run_check(1))
