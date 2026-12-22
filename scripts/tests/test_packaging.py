"""Installed resources work without repository-root helpers or configuration."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
SPEC = importlib.util.spec_from_file_location("validate_skills", ROOT / "scripts/validate_skills.py")
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)
REQUIRED_THREEJS_SKILLS = {
    "threejs-game-director",
    "threejs-gameplay-systems",
    "threejs-aaa-graphics-builder",
    "threejs-aaa-vfx-builder",
    "threejs-game-ui-designer",
    "threejs-debug-profiler",
    "threejs-qa-release",
    "threejs-3d-generator",
    "threejs-image-generator",
    "threejs-audio-generator",
}
NOISE = {".DS_Store", "__pycache__", "node_modules", "dist", "artifacts", "test-results", "coverage", "playwright-report"}


class PackagingTests(unittest.TestCase):
    def test_package_includes_existing_skills_and_required_resources(self):
        names = {entry.parent.name for entry in SKILLS.glob("*/SKILL.md")}
        self.assertLessEqual(REQUIRED_THREEJS_SKILLS, names)
        self.assertIn("game-router", names)
        self.assertIn("game-design", names)
        for name in sorted(names):
            with self.subTest(openai_yaml=name):
                self.assertTrue((SKILLS / name / "agents/openai.yaml").is_file())
        for relative in (
            "game-design/references/genre-design.md",
            "threejs-gameplay-systems/references/genre-design.md",
            "threejs-gameplay-systems/references/game-feel.md",
            "threejs-gameplay-systems/assets/threejs-vite-game/package.json",
            "threejs-gameplay-systems/scripts/create_threejs_game.py",
            "threejs-aaa-vfx-builder/references/vfx-architecture.md",
            "threejs-aaa-vfx-builder/references/vfx-shaders-and-textures.md",
            "threejs-aaa-vfx-builder/references/vfx-geometry-and-motion.md",
            "threejs-aaa-vfx-builder/assets/vfx-kit/index.ts",
            "threejs-aaa-vfx-builder/assets/vfx-kit/VfxTimeline.ts",
            "threejs-aaa-vfx-builder/assets/vfx-kit/ProceduralVfxTextures.ts",
            "threejs-aaa-vfx-builder/assets/vfx-kit/VfxGeometry.ts",
            "threejs-aaa-vfx-builder/assets/vfx-kit/VfxShaders.ts",
            "threejs-aaa-vfx-builder/assets/vfx-kit/ImpactPostPass.ts",
            "threejs-qa-release/scripts/inspect-threejs-canvas.mjs",
            "threejs-game-director/references/asset-recovery.md",
            "threejs-game-director/references/evidence-manifest.md",
            "threejs-game-director/references/workflow-evaluations.md",
        ):
            with self.subTest(path=relative):
                self.assertTrue((SKILLS / relative).is_file())

    def test_no_generated_noise_in_package(self):
        self.assertEqual([], [str(path.relative_to(SKILLS)) for path in SKILLS.rglob("*") if path.name in NOISE])

    def test_repo_skill_validator_passes(self):
        process = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/validate_skills.py"), str(SKILLS)],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(0, process.returncode, process.stdout + process.stderr)
        expected = {f"OK   {entry.parent.name}" for entry in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(expected, set(process.stdout.splitlines()))

    def test_game_design_validates_without_engine_siblings(self):
        with tempfile.TemporaryDirectory(prefix="design-only-") as directory:
            installed = Path(directory) / "game-design"
            shutil.copytree(SKILLS / "game-design", installed)
            result = subprocess.run(
                [sys.executable, "-B", "-S", str(ROOT / "scripts/validate_skills.py"), str(installed)],
                cwd=directory, text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            # The isolated CLI cannot distinguish an uninstalled sibling from a project folder.
            siblings = {
                p.parent.name for p in SKILLS.glob("*/SKILL.md")
                if p.is_file() and not p.parent.name.startswith(".") and p.parent.name != installed.name
            }
            for document in installed.rglob("*.md"):
                text = document.read_text(encoding="utf-8")
                for _, name, resource in validator.sibling_paths(text):
                    if name in siblings:
                        self.fail(f"{document.relative_to(installed)} depends on {name}/{resource}")

    def test_installed_scaffold_creator_is_self_contained(self):
        with tempfile.TemporaryDirectory(prefix="threejs-package-") as directory:
            temp = Path(directory)
            installed = temp / "installed/threejs-gameplay-systems"
            shutil.copytree(SKILLS / installed.name, installed)
            game = temp / "My Game"
            process = subprocess.run(
                [sys.executable, "-B", str(installed / "scripts/create_threejs_game.py"), str(game)],
                cwd=temp,
                text=True,
                capture_output=True,
            )
            self.assertEqual(0, process.returncode, process.stdout + process.stderr)
            self.assertEqual("my-game", json.loads((game / "package.json").read_text())["name"])
            self.assertEqual(
                (SKILLS / "threejs-qa-release/scripts/inspect-threejs-canvas.mjs").read_bytes(),
                (game / "scripts/inspect-threejs-canvas.mjs").read_bytes(),
            )
            self.assertTrue((game / "tests/visual-regression.template.ts").is_file())
            self.assertTrue((game / "src/vite-env.d.ts").is_file())

    def test_installed_helper_clis_do_not_need_repo_root(self):
        with tempfile.TemporaryDirectory(prefix="threejs-cli-") as directory:
            temp = Path(directory)
            for name, executable, relative in (
                ("game-router", sys.executable, "scripts/route.py"),
                ("threejs-game-director", sys.executable, "scripts/check_evidence.py"),
                ("threejs-3d-generator", sys.executable, "scripts/threejs_3d_asset.py"),
                ("threejs-audio-generator", sys.executable, "scripts/threejs_audio_asset.py"),
                ("threejs-image-generator", sys.executable, "scripts/generate_image.py"),
                ("threejs-qa-release", "node", "scripts/inspect-threejs-canvas.mjs"),
            ):
                with self.subTest(skill=name):
                    installed = temp / name
                    shutil.copytree(SKILLS / name, installed)
                    process = subprocess.run(
                        [executable, str(installed / relative), "--help"],
                        cwd=temp,
                        text=True,
                        capture_output=True,
                    )
                    self.assertEqual(0, process.returncode, process.stdout + process.stderr)
                    self.assertIn("usage", process.stdout.lower())


if __name__ == "__main__":
    unittest.main()
