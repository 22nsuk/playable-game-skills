"""Filesystem and CLI checks for the packaged evidence verifier."""

import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib


SCRIPT = Path(__file__).resolve().parents[2] / "skills/threejs-game-director/scripts/check_evidence.py"
SPEC = importlib.util.spec_from_file_location("check_evidence", SCRIPT)
evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence)


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


PNG_HEADER = b"\x89PNG\r\n\x1a\n"
PNG_INFO = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 20, 20, 8, 2, 0, 0, 0))
SCANLINES = b"".join(b"\0" + bytes([y, 127, 250]) * 20 for y in range(20))
PIXELS = zlib.compress(SCANLINES, level=0)
PNG_END = png_chunk(b"IEND", b"")
PNG = PNG_HEADER + PNG_INFO + png_chunk(b"IDAT", PIXELS) + PNG_END


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="threejs-evidence-")
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.manifest_path = self.project / "artifacts/evidence.json"

    def write_json(self, path, data):
        target = self.project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data), encoding="utf-8")
        return target

    def capture(self, mode="desktop", state="active-play", run_id="run-123", **overrides):
        stem = f"{mode}-{state or 'default'}"
        screenshot = self.project / f"artifacts/{stem}.png"
        screenshot.parent.mkdir(parents=True, exist_ok=True)
        screenshot.write_bytes(PNG)
        data = {"runId": run_id, "mode": mode, "state": state,
                "requestedState": state, "appliedState": state,
                "screenshotPath": str(screenshot), "result": {"ok": True},
                "consoleErrors": [], "pageErrors": []}
        data.update(overrides)
        path = f"artifacts/{stem}.json"
        self.write_json(path, data)
        return {"mode": mode, "state": state, "report": path}

    def verify(self, captures, **overrides):
        manifest = {"version": 1, "runId": "run-123", "captures": captures}
        manifest.update(overrides)
        self.write_json("artifacts/evidence.json", manifest)
        return evidence.check_manifest(self.project, self.manifest_path)

    def test_current_run_desktop_and_mobile(self):
        ok, bad = self.verify([self.capture(), self.capture("mobile", "boss")])
        self.assertEqual([], bad)
        self.assertEqual(2, len(ok))

    def test_missing_declared_capture_fails(self):
        captures = [self.capture(), {"mode": "mobile", "state": "boss", "report": "artifacts/missing.json"}]
        self.assertTrue(self.verify(captures)[1])

    def test_unrelated_old_failed_and_malformed_reports_are_ignored(self):
        self.write_json("artifacts/old.json", {"screenshotPath": "gone.png", "result": {"ok": False}})
        (self.project / "artifacts/broken.json").write_text("not json")
        self.assertEqual([], self.verify([self.capture()])[1])

    def test_stale_declared_report_fails(self):
        self.assertTrue(self.verify([self.capture(run_id="yesterday")])[1])

    def test_pinned_preview_requires_matching_requested_and_verified_urls(self):
        preview = "http://127.0.0.1:4188/"
        dev = "http://127.0.0.1:5188/"
        self.assertEqual([], self.verify([self.capture(url=preview, verifiedUrl=preview)], targetUrl=preview)[1])
        for fields in ({"url": dev, "verifiedUrl": dev}, {"url": preview}, {"url": preview, "verifiedUrl": dev}):
            with self.subTest(fields=fields):
                self.assertTrue(self.verify([self.capture(**fields)], targetUrl=preview)[1])
        self.assertTrue(self.verify([self.capture()], targetUrl=None)[1])

    def test_scheme_check_ignores_case_but_report_urls_must_match_exactly(self):
        for scheme in ("HTTP", "hTtPs"):
            with self.subTest(scheme=scheme):
                target = f"{scheme}://example.test/Game"
                capture = self.capture(url=target, verifiedUrl=target)
                self.assertEqual([], self.verify([capture], targetUrl=target)[1])
                self.assertTrue(self.verify([capture], targetUrl=f"{scheme.lower()}://example.test/Game")[1])
                self.assertTrue(self.verify([capture], targetUrl=f"{scheme}://example.test/game")[1])
        invalid = "ftp://example.test/Game"
        self.assertTrue(self.verify([self.capture(url=invalid, verifiedUrl=invalid)], targetUrl=invalid)[1])

    def test_legacy_report_cannot_establish_acknowledged_capture(self):
        capture = self.capture()
        path = self.project / capture["report"]
        data = json.loads(path.read_text())
        del data["appliedState"]
        path.write_text(json.dumps(data))
        self.assertTrue(self.verify([capture])[1])

    def test_wrong_applied_state_fails(self):
        self.assertTrue(self.verify([self.capture(state="boss", appliedState="active-play")])[1])

    def test_wrong_requested_state_fails(self):
        self.assertTrue(self.verify([self.capture(requestedState="unknown")])[1])

    def test_wrong_mode_fails(self):
        capture = self.capture()
        capture["mode"] = "mobile"
        self.assertTrue(self.verify([capture])[1])

    def test_null_state_is_explicit_and_supported(self):
        self.assertEqual([], self.verify([self.capture(state=None)])[1])

    def test_duplicate_capture_fails(self):
        capture = self.capture()
        self.assertTrue(self.verify([capture, capture])[1])

    def test_reused_report_cannot_fill_two_slots(self):
        capture = self.capture()
        second = {**capture, "mode": "mobile"}
        self.assertTrue(self.verify([capture, second])[1])

    def test_missing_screenshot_and_stub_screenshot_fail(self):
        capture = self.capture()
        shot = self.project / "artifacts/desktop-active-play.png"
        shot.unlink()
        self.assertTrue(self.verify([capture])[1])
        shot.write_bytes(b"")
        self.assertTrue(self.verify([capture])[1])

    def test_missing_screenshot_field_fails(self):
        self.assertTrue(self.verify([self.capture(screenshotPath=None)])[1])

    def test_manifest_screenshots_must_be_the_paired_png(self):
        self.write_json("metrics.json", {})
        self.assertTrue(self.verify([self.capture(mode, screenshotPath="metrics.json")
                                     for mode in ("desktop", "mobile")])[1])

    def test_unrelated_png_cannot_substitute_for_capture(self):
        self.capture("desktop")
        self.assertTrue(self.verify([self.capture("mobile", screenshotPath="artifacts/desktop-active-play.png")])[1])

    def test_screenshot_header_must_match(self):
        capture = self.capture()
        (self.project / "artifacts/desktop-active-play.png").write_bytes(b"\xff\xd8\xff" + bytes(1024))
        self.assertTrue(self.verify([capture])[1])

    def test_screenshot_requires_a_complete_png(self):
        capture = self.capture()
        image = self.project / "artifacts/desktop-active-play.png"
        for name, payload in (
            ("signature only", PNG_HEADER + bytes(1024)),
            ("missing IHDR", PNG_HEADER + png_chunk(b"IDAT", PIXELS) + PNG_END),
            ("truncated IEND", PNG[:-1]),
            ("truncated compressed stream", PNG_HEADER + PNG_INFO + png_chunk(b"IDAT", PIXELS[:-1]) + PNG_END),
            ("wrong scanline size", PNG_HEADER + PNG_INFO +
             png_chunk(b"IDAT", zlib.compress(SCANLINES[:-1], level=0)) + PNG_END),
            ("chunk checksum", PNG[:-1] + b"\0"),
            ("noncontiguous data", PNG_HEADER + PNG_INFO + png_chunk(b"IDAT", PIXELS[:8]) +
             png_chunk(b"tEXt", b"Comment\0Break") + png_chunk(b"IDAT", PIXELS[8:]) + PNG_END),
        ):
            with self.subTest(name=name):
                image.write_bytes(payload)
                self.assertTrue(self.verify([capture])[1])

    def test_multiple_image_data_chunks_share_one_compressed_stream(self):
        capture = self.capture()
        image = self.project / "artifacts/desktop-active-play.png"
        info = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 128, 64, 8, 6, 0, 0, 0))
        pixels = zlib.compress((b"\0" + b"\xff\x55\xaa\xff" * 128) * 64, level=0)
        image.write_bytes(PNG_HEADER + info + png_chunk(b"IDAT", pixels[:8]) +
                          png_chunk(b"IDAT", pixels[8:]) + PNG_END)
        self.assertEqual([], self.verify([capture])[1])

    def test_every_scanline_requires_a_known_filter(self):
        capture = self.capture()
        image = self.project / "artifacts/desktop-active-play.png"
        # Adam7 splits the 20x20 image into seven smaller ones, given as width and height.
        for interlace, passes in enumerate((((20, 20),), ((3, 3), (2, 3), (5, 2), (5, 5), (10, 5), (10, 10), (20, 10)))):
            info = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 20, 20, 8, 2, 0, 0, interlace))
            rows = [bytearray(1 + 3 * width) for width, height in passes for _ in range(height)]
            for index in (0, 10, len(rows) - 1):
                for value in (4, 5, 255):
                    with self.subTest(interlace=interlace, row=index, filter=value):
                        rows[index][0] = value
                        image.write_bytes(PNG_HEADER + info + png_chunk(b"IDAT", zlib.compress(b"".join(rows), level=0))
                                          + PNG_END)
                        self.assertEqual(value > 4, bool(self.verify([capture])[1]))
                rows[index][0] = 0

    def test_scanline_filters_are_checked_beyond_the_first_data_chunk(self):
        capture = self.capture()
        image = self.project / "artifacts/desktop-active-play.png"
        info = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 128, 64, 8, 6, 0, 0, 0))
        rows = [bytearray(1 + 4 * 128) for _ in range(64)]
        for value in (4, 5):
            rows[-1][0] = value
            pixels = zlib.compress(b"".join(rows), level=0)
            image.write_bytes(PNG_HEADER + info + png_chunk(b"IDAT", pixels[:20000]) +
                              png_chunk(b"IDAT", pixels[20000:]) + PNG_END)
            failures = self.verify([capture])[1]
            self.assertEqual(value > 4, any("invalid PNG" in failure for failure in failures), failures)

    def test_two_names_for_one_image_cannot_cover_two_captures(self):
        captures = [self.capture(), self.capture("mobile")]
        mobile = self.project / "artifacts/mobile-active-play.png"
        mobile.unlink()
        os.link(self.project / "artifacts/desktop-active-play.png", mobile)
        self.assertTrue(self.verify(captures)[1])

    def test_invalid_report_path_fails_cleanly(self):
        capture = dict(self.capture(), report="bad\0name.json")
        self.assertIn("capture", self.verify([capture])[1][0])

    def test_errors_and_blank_pixels_fail(self):
        for overrides in ({"consoleErrors": ["asset failed"]}, {"pageErrors": ["boom"]},
                          {"result": {"ok": False}}, {"result": {"ok": "true"}}, {"result": []}):
            with self.subTest(overrides=overrides):
                self.assertTrue(self.verify([self.capture(**overrides)])[1])

    def test_malformed_report_fails_cleanly(self):
        capture = self.capture()
        (self.project / capture["report"]).write_text("[]")
        self.assertTrue(self.verify([capture])[1])

    def test_invalid_manifests_fail(self):
        for patch in ({"version": True}, {"version": 2}, {"runId": ""}, {"captures": []},
                      {"captures": [{}]}, {"captures": [None]}, {"artifacts": "file.png"}):
            with self.subTest(patch=patch):
                manifest = {"version": 1, "runId": "run-123", "captures": [self.capture()], **patch}
                self.write_json("artifacts/evidence.json", manifest)
                self.assertTrue(evidence.check_manifest(self.project, self.manifest_path)[1])

    def test_absolute_report_path_and_artifact_with_spaces(self):
        capture = self.capture()
        capture["report"] = str(self.project / capture["report"])
        path = self.project / "assets/hero model.glb"
        path.parent.mkdir()
        path.write_bytes(b"model fixture" * 100)
        ok, bad = self.verify([capture], artifacts=[str(path)])
        self.assertEqual([], bad)
        self.assertEqual(2, len(ok))

    def test_artifact_directory_is_not_a_file(self):
        path = self.project / "fake.png"
        path.mkdir()
        self.assertTrue(evidence.check_artifacts([str(path)], [self.project])[1])

    def test_manifest_does_not_resolve_files_from_unrelated_working_directory(self):
        with tempfile.TemporaryDirectory(prefix="unrelated-evidence-") as directory:
            outside = Path(directory)
            (outside / "outside.png").write_bytes(b"image fixture" * 100)
            (outside / "motion.webm").write_bytes(b"motion fixture" * 100)
            previous = Path.cwd()
            try:
                os.chdir(outside)
                capture = self.capture(screenshotPath="outside.png")
                self.assertTrue(self.verify([capture])[1])
                self.assertTrue(self.verify([self.capture()], artifacts=["motion.webm"])[1])
                self.assertEqual([], self.verify([self.capture()], artifacts=[str(outside / "motion.webm")])[1])
            finally:
                os.chdir(previous)

    def test_manifest_does_not_resolve_screenshots_relative_to_report_folder(self):
        capture = self.capture(screenshotPath="desktop-active-play.png")
        self.assertTrue(self.verify([capture])[1])

    def test_inline_commands_and_remote_urls_are_not_filenames(self):
        text = "Run `python3 check_evidence.py . --manifest artifacts/evidence.json`. "
        text += "Then `node scripts/inspect.mjs --out artifacts/capture.json`. "
        text += "`https://example.com/model.glb` is remote. Evidence: `assets/hero model.glb`."
        self.assertEqual(["assets/hero model.glb"], evidence.find_paths(text))

    def test_markdown_and_code_paths_preserve_spaces_and_absolute_roots(self):
        text = "[Shot](/tmp/My Game/artifacts/active play.png) "
        text += "![Other](<artifacts/pause (mobile).png>) `assets/hero model.glb` "
        text += "[Encoded](artifacts/shot%20two.png) [Remote](https://example.com/remote.png) "
        text += "`src/config.json` artifacts/regular.json"
        self.assertEqual([
            "/tmp/My Game/artifacts/active play.png", "artifacts/pause (mobile).png",
            "assets/hero model.glb", "artifacts/shot two.png", "artifacts/regular.json",
        ], evidence.find_paths(text))

    def test_basic_report_mode_is_backward_compatible(self):
        self.capture()
        self.write_json("data/metrics.json", {"frames": 120})
        report = self.project / "artifacts/report.md"
        report.write_text("[Shot](artifacts/desktop-active-play.png) `data/metrics.json`")
        process = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.project),
                                  "--report", str(report)], capture_output=True, text=True)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        self.assertIn("Legacy mode", process.stdout)

    def test_manifest_cli_does_not_scan_history(self):
        self.verify([self.capture()])
        self.write_json("old.json", {"screenshotPath": "gone.png", "result": {"ok": False}})
        process = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.project),
                                  "--manifest", "artifacts/evidence.json"], capture_output=True, text=True)
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)

    def test_manifest_cannot_skip_inspector(self):
        process = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.project),
                                  "--manifest", "missing.json", "--skip-inspector"], capture_output=True, text=True)
        self.assertNotEqual(0, process.returncode)

    def test_skip_inspector_needs_a_report(self):
        process = subprocess.run([sys.executable, "-B", SCRIPT, self.project, "--skip-inspector"],
                                 capture_output=True, text=True)
        self.assertNotEqual(0, process.returncode)
        self.assertIn("--report", process.stderr)

    def test_drive_letter_paths_cannot_disappear(self):
        self.write_json("metrics.json", {})
        report = self.project / "report.md"
        for citation, path in (("[Shot](C:/missing/mobile.png)", "C:/missing/mobile.png"),
                               ("C:/x.png", "C:/x.png"), (r"C:\x.png", r"C:\x.png"),
                               (r"C:\missing\mobile.png", r"C:\missing\mobile.png")):
            with self.subTest(citation=citation):
                report.write_text("[Data](metrics.json) " + citation, encoding="utf-8")
                process = subprocess.run([sys.executable, "-B", SCRIPT, self.project, "--skip-inspector",
                                          "--report", report], capture_output=True, text=True)
                self.assertEqual(1, process.returncode, process.stdout + process.stderr)
                self.assertIn(path, process.stdout)


if __name__ == "__main__":
    unittest.main()
