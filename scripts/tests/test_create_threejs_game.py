import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


GENERATOR = Path(__file__).resolve().parents[2] / "skills/threejs-gameplay-systems/scripts/create_threejs_game.py"


class CreateThreejsGameTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="threejs-generator-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.script = self.root / "scripts" / GENERATOR.name
        self.script.parent.mkdir()
        shutil.copyfile(GENERATOR, self.script)
        self.scaffold = self.root / "assets/threejs-vite-game"
        self.scaffold.mkdir(parents=True)
        (self.scaffold / "package.json").write_text('{"name":"starter"}', encoding="utf-8")

    def generate(self, target, *flags):
        return subprocess.run(
            [sys.executable, "-B", self.script, target, *flags],
            cwd=self.root, capture_output=True, text=True,
        )

    def snapshot(self):
        return {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}

    def test_scaffold_and_descendants_are_never_destinations(self):
        # An excluded subtree keeps a regressed copy from recursing indefinitely.
        for target in (self.scaffold, self.scaffold / "dist" / "game"):
            for flags in ((), ("--force",)):
                with self.subTest(target=target, flags=flags):
                    before = self.snapshot()
                    result = self.generate(target, *flags)
                    self.assertEqual(self.snapshot(), before)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("outside the scaffold", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)

    def test_existing_file_is_not_a_target(self):
        target = self.root / "game"
        target.write_text("preserve me", encoding="utf-8")
        before = self.snapshot()
        for flags in ((), ("--force",)):
            with self.subTest(flags=flags):
                result = self.generate(target, *flags)
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(result.returncode, 1)
                self.assertIn("not a directory", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_force_overwrites_only_colliding_files_in_a_nonempty_directory(self):
        target = self.root / "My Game"
        target.mkdir()
        package = target / "package.json"
        package.write_text("old", encoding="utf-8")
        extra = target / "unrelated.txt"
        extra.write_text("keep", encoding="utf-8")
        before = self.snapshot()
        rejected = self.generate(target)
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("--force", rejected.stderr)
        self.assertEqual(self.snapshot(), before)

        created = self.generate(target, "--force")
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(json.loads(package.read_text(encoding="utf-8"))["name"], "my-game")
        self.assertEqual(extra.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
