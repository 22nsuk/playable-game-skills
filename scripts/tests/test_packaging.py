"""Installed resources work without repository-root helpers or configuration."""

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit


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
NOISE = {".DS_Store", ".godot", "__pycache__", "node_modules", "dist", "artifacts", "test-results", "coverage", "playwright-report"}

# Prompt forms in the README also allow "Use name", $name and /name.
SKILL_CALL = re.compile(
    r"(?:(?:^|[\s`])[$/]|[\[(]\$|(?i:\b(?:use|load|invoke|call))\s+)"
    r"([a-z0-9][a-z0-9-]*)(?![\w/-]|\.\w)"
)


def external_skill_dependencies(document, installed, siblings):
    """Check named calls and resolve links against the original pack's inventory."""
    markdown = document.read_text(encoding="utf-8")
    prose = validator.strip_fenced_blocks(markdown)
    names = {name for _, name in validator.INLINE_SKILL_NAME.findall(prose)}
    names.update(SKILL_CALL.findall(prose))
    yield from sorted(names & siblings)

    for path in validator.referenced_paths(markdown):
        if not path or Path(path).anchor or urlsplit(path).scheme:
            continue
        target = Path(os.path.normpath(document.parent / path))
        if installed.parent not in target.parents:
            continue
        relative = target.relative_to(installed.parent)
        if relative.parts[0] in siblings:
            yield relative.as_posix()
        elif relative.parts[0] == installed.name and not target.exists():
            # Pack shorthand such as router/scripts/check.py can omit the relative prefix.
            match = validator.SIBLING_PREFIX.match(path)
            if match and match[1] != "../" and match[2] in siblings:
                yield path


class PackagingTests(unittest.TestCase):
    def test_package_includes_existing_skills_and_required_resources(self):
        names = {entry.parent.name for entry in SKILLS.glob("*/SKILL.md")}
        self.assertLessEqual(REQUIRED_THREEJS_SKILLS, names)
        self.assertIn("game-router", names)
        self.assertIn("game-director", names)
        self.assertIn("game-design", names)
        self.assertIn("game-art-direction", names)
        self.assertIn("game-asset-production", names)
        self.assertIn("game-feel", names)
        self.assertIn("game-qa", names)
        self.assertIn("godot4-gdscript", names)
        for name in sorted(names):
            with self.subTest(openai_yaml=name):
                self.assertTrue((SKILLS / name / "agents/openai.yaml").is_file())
        for relative in (
            "game-director/references/play-record.md",
            "game-design/references/genre-design.md",
            "game-art-direction/references/visual-brief.md",
            "game-art-direction/assets/compare.html",
            "game-asset-production/references/production-record.md",
            "game-asset-production/references/media-checks.md",
            "game-feel/references/response-tests.md",
            "game-qa/references/runtime-evidence.md",
            "game-qa/scripts/check_qa.py",
            "godot4-gdscript/references/verification.md",
            "godot4-gdscript/references/night-ferry.md",
            "godot4-gdscript/references/realtime.md",
            "godot4-gdscript/references/godot-ai.md",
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

    def test_standalone_skills_validate_without_siblings(self):
        for name in ("game-design", "game-art-direction", "game-asset-production",
                     "game-feel", "game-qa", "godot4-gdscript"):
            with self.subTest(skill=name), tempfile.TemporaryDirectory() as directory:
                self.check_standalone(Path(directory), name)

    def check_standalone(self, directory, name):
        installed = directory / name
        shutil.copytree(SKILLS / name, installed)
        result = subprocess.run(
            [sys.executable, "-B", "-S", str(ROOT / "scripts/validate_skills.py"), str(installed)],
            cwd=directory, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        # The isolated CLI cannot discover other skill families in the original pack.
        siblings = {
            p.parent.name for p in SKILLS.glob("*/SKILL.md")
            if p.is_file() and not p.parent.name.startswith(".") and p.parent.name != installed.name
        }
        for document in installed.rglob("*.md"):
            for dependency in external_skill_dependencies(document, installed, siblings):
                self.fail(f"{document.relative_to(installed)} depends on {dependency}")

    def test_standalone_skill_detects_named_sibling_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            installed = Path(directory) / "game-design"
            (installed / "references").mkdir(parents=True)
            sibling = "threejs-gameplay-systems"
            siblings = {sibling, "router"}
            for document in (installed / "SKILL.md", installed / "references/notes.md"):
                for text, expected in (
                    (f"Use `{sibling}` first.", [sibling]),
                    (f"Use {sibling} for implementation.", [sibling]),
                    (f"Load {sibling}.", [sibling]),
                    ("Invoke `$router`.", ["router"]),
                    ("Use $router.", ["router"]),
                    ("Run `/router`.", ["router"]),
                    (f"Call /router then use `{sibling}`.", ["router", sibling]),
                    ("Use `game-design`, $game-design and `my-game`.", []),
                    ("The router is optional. Use `router-tools` and $router-tools.", []),
                    ("Use router/assets/icon.png.", ["router/assets/icon.png"]),
                    ("Use router.md, [guide](https://example.org/router) and [site](/router).", []),
                    (f"```text\nUse `{sibling}` and $router.\n```", []),
                ):
                    with self.subTest(document=document, text=text):
                        document.write_text(text, encoding="utf-8")
                        self.assertEqual(list(external_skill_dependencies(document, installed, siblings)), expected)

    def test_relative_skill_links_follow_the_document_location(self):
        with tempfile.TemporaryDirectory() as directory:
            installed = Path(directory) / "game-design"
            nested = installed / "references/notes.md"
            deeper = nested.parent / "examples/notes.md"
            deeper.parent.mkdir(parents=True)
            resource = "threejs-gameplay-systems/references/genre-design.md"
            siblings = {"threejs-gameplay-systems"}
            for document, link, expected in (
                (nested, f"[guide](../../{resource})", [resource]),
                (nested, f"[guide]: <%2E%2E/../{resource}#rules>", [resource]),
                (nested, f"`../../{resource}`", [resource]),
                (deeper, f"[guide](../../{resource})", []),
                (deeper, f"[guide](../../../{resource})", [resource]),
                (nested, f"[guide](../{resource})", []),
                (installed / "SKILL.md", f"[guide](../{resource})", [resource]),
                (nested, f"[guide]({resource})", [resource]),
                (nested, f"[guide](https://example.org/{resource})", []),
                (nested, "[design](../SKILL.md#design-first)", []),
            ):
                with self.subTest(document=document, link=link):
                    document.write_text(link, encoding="utf-8")
                    self.assertEqual(list(external_skill_dependencies(document, installed, siblings)), expected)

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
                ("game-qa", sys.executable, "scripts/check_qa.py"),
                ("godot4-gdscript", sys.executable, "scripts/create_game.py"),
                ("godot4-gdscript", sys.executable, "scripts/probe_editor.py"),
                ("threejs-game-director", sys.executable, "scripts/check_evidence.py"),
                ("threejs-3d-generator", sys.executable, "scripts/threejs_3d_asset.py"),
                ("threejs-audio-generator", sys.executable, "scripts/threejs_audio_asset.py"),
                ("threejs-image-generator", sys.executable, "scripts/generate_image.py"),
                ("threejs-qa-release", "node", "scripts/inspect-threejs-canvas.mjs"),
            ):
                with self.subTest(skill=name):
                    installed = temp / Path(relative).stem / name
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
