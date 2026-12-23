"""Exercise isolated Godot starters. Set GODOT_BIN for the real engine tests."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[2] / "skills/godot4-gdscript"
GODOT = os.environ.get("GODOT_BIN")
GODOT_DATA_ENV = {"win32": "APPDATA", "darwin": "HOME"}.get(sys.platform, "XDG_DATA_HOME")
REALTIME = ("realtime-2d", "realtime-3d")


class GodotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="godot trial ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.installed = self.root / "pack" / SKILL.name
        shutil.copytree(SKILL, self.installed)
        self.game = self.root / "night-ferry"
        self.create = [sys.executable, "-B", "-S", str(self.installed / "scripts/create_game.py")]

    def execute(self, *args):
        env = os.environ.copy()
        if args[0] == GODOT:
            # Godot keys user:// by project name. Give each launch its own data root.
            env[GODOT_DATA_ENV] = tempfile.mkdtemp(prefix="profile-", dir=self.root)
        return subprocess.run(args, cwd=self.root, env=env, capture_output=True,
                              encoding="utf-8", timeout=40)

    def command(self, *args, status=0):
        result = self.execute(*args)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, status, output)
        return output

    def test_new_copy_only(self):
        source = self.installed / "assets/night-ferry"
        (source / ".godot").mkdir()
        (source / ".godot/cache").touch()
        self.command(*self.create, self.game)
        self.assertFalse((self.game / ".godot").exists())
        for name in ("project.godot", "main.tscn", "main.gd", "voyage.gd", "tests/check.gd"):
            self.assertEqual((source / name).read_bytes(), (self.game / name).read_bytes())
        marker = self.game / "main.gd"
        marker.write_text("user changes")
        self.assertIn("already exists", self.command(*self.create, self.game, status=2))
        self.assertEqual(marker.read_text(), "user changes")
        self.command(*self.create, source / "recursive", status=2)
        self.assertFalse((source / "recursive").exists())

    def test_template_selection(self):
        for template in REALTIME:
            with self.subTest(template=template):
                dest = self.root / template
                self.command(*self.create, "--template", template, dest)
                source = self.installed / "assets" / template
                for name in ("project.godot", "main.tscn", "main.gd", "tests/check.gd"):
                    self.assertEqual((source / name).read_bytes(), (dest / name).read_bytes())
                self.command(*self.create, "--template", template, dest, status=2)
        self.command(*self.create, "--template", "../night-ferry", self.game, status=2)
        self.assertFalse(self.game.exists())
        nested = self.installed / "assets/night-ferry/another"
        self.command(*self.create, "--template", "realtime-2d", nested, status=2)
        self.assertFalse(nested.exists())

    def engine(self, *args, template="night-ferry"):
        game = self.root / template
        self.command(*self.create, "--template", template, game)
        self.assertTrue(self.command(GODOT, "--version").startswith("4."))
        return [GODOT, *args, "--path", game, "--script", "res://tests/check.gd"]

    def assert_playthrough(self, command, title="Night Ferry"):
        output = self.command(*command)
        self.assertNotIn("ERROR:", output)
        self.assertIn(f"PASS {title}", output)

    @unittest.skipUnless(GODOT, "set GODOT_BIN to an absolute Godot 4 executable path")
    def test_realtime_physics(self):
        for template in REALTIME:
            with self.subTest(template=template):
                self.assert_playthrough(self.engine("--headless", template=template), template)

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_realtime_rendered(self):
        for template in REALTIME:
            with self.subTest(template=template):
                self.assert_playthrough(self.engine("--audio-driver", "Dummy", template=template), template)

    @unittest.skipUnless(GODOT, "set GODOT_BIN to an absolute Godot 4 executable path")
    def test_headless_rules_and_broken_controls(self):
        command = self.engine("--headless")
        self.assert_playthrough(command)
        logs = list(self.root.rglob("godot.log"))
        self.assertEqual(len(logs), 1, logs)
        self.assertIn("PASS Night Ferry", logs[0].read_text(encoding="utf-8"))
        capture = self.root / "headless.png"
        self.command(*command, "--", capture, status=2)
        self.assertFalse(capture.exists())

        # A broken key binding must fail the real scenario even when the model works.
        script = self.game / "main.gd"
        script.write_text(script.read_text(encoding="utf-8").replace('"ui_right"', '"ui_cancel"'),
                          encoding="utf-8")
        self.assertIn("All lanterns", self.command(*command, status=1))

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_rejection_clears_and_capture_paths_are_distinct(self):
        command = self.engine("--audio-driver", "Dummy")
        play, fork = self.root / "play.png", self.root / "fork.png"
        self.command(*command, "--", play, fork, fork, status=2)
        self.assertFalse(fork.exists())
        self.assertFalse(play.exists())

        # Keep the rejection after moving north. The route itself still works.
        script = self.game / "main.gd"
        source = script.read_text(encoding="utf-8").replace(
            "blocked = not voyage.sail(step)",
            "blocked = not voyage.sail(step) or voyage.boat == Vector2i(2, 1)")
        script.write_text(source, encoding="utf-8")
        output = self.command(*command, "--", play, fork, self.root / "blocked.png", status=1)
        self.assertIn("Next legal move must clear the wake rejection", output)

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_rendered_ferry_at_scaled_resolutions(self):
        command = self.engine("--audio-driver", "Dummy")
        # A wider window leaves bars outside the captured viewport texture.
        for resolution, size in (("1920x1200", (1920, 1200)), ("1280x720", (1152, 720))):
            with self.subTest(resolution=resolution):
                capture = self.root / f"{resolution}.png"
                self.assert_playthrough([*command, "--resolution", resolution, "--", capture])
                # Check the PNG dimensions so a silently ignored resize cannot pass.
                self.assertEqual(struct.unpack_from(">II", capture.read_bytes(), 16), size)

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_concurrent_captures_preserve_the_winning_image(self):
        command = self.engine("--audio-driver", "Dummy")
        capture = self.root / "shared.png"
        lock = self.root / "shared.png.lock"
        sizes = [(960, 600), (1440, 900)]

        def render(size):
            return self.execute(*command, "--resolution", "%dx%d" % size, "--", capture)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(render, sizes))
        codes = [result.returncode for result in results]
        self.assertCountEqual(codes, [0, 2], results)
        winner = codes.index(0)
        self.assertIn("PASS Night Ferry", results[winner].stdout)
        # The two processes share a PNG destination, but never a user:// log.
        self.assertEqual(len(list(self.root.rglob("godot.log"))), 2)
        self.assertEqual(struct.unpack_from(">II", capture.read_bytes(), 16), sizes[winner])
        self.assertFalse(lock.exists())

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_reserved_capture_is_left_alone(self):
        command = self.engine("--audio-driver", "Dummy")
        capture = self.root / "reserved.png"
        lock = self.root / "reserved.png.lock"
        lock.mkdir()
        self.command(*command, "--", capture, status=2)
        self.assertFalse(capture.exists())
        self.assertTrue(lock.is_dir())

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_capture_written_after_startup_is_preserved(self):
        command = self.engine("--audio-driver", "Dummy")
        capture = self.root / "late.png"
        # Model another writer finishing after preflight, before this run saves.
        with (self.game / "main.gd").open("a", encoding="utf-8") as script:
            script.write(
                "\nfunc _ready() -> void:\n"
                "\tvar file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)\n"
                '\tfile.store_string("earlier evidence")\n'
                "\tfile.close()\n"
            )
        self.command(*command, "--", capture, status=2)
        self.assertEqual(capture.read_bytes(), b"earlier evidence")
        self.assertFalse((self.root / "late.png.lock").exists())

    @unittest.skipUnless(GODOT, "set GODOT_BIN and provide a display for rendered checks")
    def test_rendered_play_and_capture(self):
        capture = self.root / "active play.png"
        command = [*self.engine("--audio-driver", "Dummy"), "--"]
        self.assert_playthrough([*command, capture])
        image = capture.read_bytes()
        self.assertTrue(image.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertGreater(len(image), 1024)
        self.command(*command, capture, status=2)
        self.assertEqual(capture.read_bytes(), image)

        # The rules still advance when the board never repaints.
        script = self.game / "main.gd"
        script.write_text(script.read_text(encoding="utf-8").replace("queue_redraw()", "pass"),
                          encoding="utf-8")
        frozen = self.root / "frozen.png"
        output = self.command(*command, frozen, status=1)
        self.assertIn("Expected ferry to move on screen", output)
        self.assertNotIn("PASS Night Ferry", output)
