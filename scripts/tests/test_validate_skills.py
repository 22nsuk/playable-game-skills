"""Run the standalone skill validator without optional YAML packages."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "validate_skills.py"


class StandaloneValidatorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.skill = Path(temp.name) / "router"
        self.metadata = self.skill / "agents/openai.yaml"
        self.metadata.parent.mkdir(parents=True)
        self.metadata.write_text("interface:\n  display_name: Router\n  short_description: Route\n"
                                 "  default_prompt: Route a game\n", encoding="utf-8")

    def validate(self, body, success=False):
        (self.skill / "SKILL.md").write_text(
            f"---\nname: router\ndescription: Route games.\n---\n{body}\n", encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", "-S", SCRIPT, self.skill],
                                text=True, capture_output=True)
        self.assertEqual(success, result.returncode == 0, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_interface_keys_belong_to_the_interface_mapping(self):
        metadata = self.metadata.read_text(encoding="utf-8")
        for parent in ("notinterface:", "interface:\n  display_name: Test\nother:", "interface:\n  nested:"):
            with self.subTest(parent=parent):
                content = metadata.replace("interface:", parent)
                if "nested" in parent:
                    content = content.replace("\n  ", "\n    ").replace("    nested:", "  nested:")
                self.metadata.write_text(content, encoding="utf-8")
                self.assertIn("interface", self.validate(""))

    def test_local_files_use_decoded_link_destinations(self):
        for link, path in (("[run](scripts/run.py)", "scripts/run.py"),
                           ("`scripts/check.sh`", "scripts/check.sh"),
                           ("[see](references/my%20notes.md#intro)", "references/my notes.md"),
                           ("[run][file]\n\n[file]: ./scripts/an%20example.py?v=2", "scripts/an example.py")):
            with self.subTest(link=link):
                self.assertIn(path, self.validate(link))
                target = self.skill / path
                target.parent.mkdir(exist_ok=True)
                target.touch()
                self.validate(link, success=True)

    def test_local_code_paths_ignore_arguments_and_anchors(self):
        for literal, path in (("scripts/run.py --help", "scripts/run.py"),
                              ("scripts/run.cjs --help", "scripts/run.cjs"),
                              ("scripts/run.mjs --help", "scripts/run.mjs"),
                              ("scripts/run.js --help", "scripts/run.js"),
                              ("scripts/run.sh --help", "scripts/run.sh"),
                              ("scripts/run.py project", "scripts/run.py"),
                              ("references/file.md#anchor", "references/file.md"),
                              ("scripts/my tool.py --check", "scripts/my tool.py"),
                              ("references/long name.md#intro", "references/long name.md")):
            with self.subTest(literal=literal):
                target = self.skill / path
                target.parent.mkdir(exist_ok=True)
                target.touch()
                self.validate(f"`{literal}`", success=True)
