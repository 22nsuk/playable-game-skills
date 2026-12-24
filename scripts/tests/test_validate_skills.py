"""Run the standalone skill validator without optional YAML packages."""

import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "validate_skills.py"
SPEC = importlib.util.spec_from_file_location("validate_skills", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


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

    def test_multi_line_metadata_is_read_without_pyyaml(self):
        first_keys = self.metadata.read_text(encoding="utf-8").partition("  default_prompt:")[0]
        prompt = "Use $router: pick a game\nand play it."
        folded = prompt.replace("\n", " ")
        for value, expected in (
            (">-\n    Use $router: pick a game\n    and play it.", folded),
            ("> # folded\n    Use $router: pick a game\n    and play it.", folded),
            ("|\n    Use $router: pick a game\n    and play it.", prompt),
            ("|-\n    Use $router: pick a game\n\n    # and play it.", "Use $router: pick a game\n\n# and play it."),
            ('"Use $router: pick a game\n    and play it."', folded),
            ("'Use $router: pick a game\n\n    and play it.' # note", prompt),
            ('"Use $router: pick a game\n  and play it."', folded),
            ("Use $router\n    and play https://example.test", "Use $router and play https://example.test"),
            ("Use $router # note: a comment", "Use $router"),
            ("\n    Use $router\n    and play it. # note: a comment", "Use $router and play it."),
            ("\n    Use $router # note: a comment", "Use $router"),
            ("\n    'Use $router: pick a game'", "Use $router: pick a game"),
        ):
            with self.subTest(value=value):
                content = f"{first_keys}  default_prompt: {value}\n  extra: kept\n"
                interface = validator._parse_simple_yaml_mapping(content)["interface"]
                self.assertEqual(expected, interface["default_prompt"].strip())
                self.assertEqual("kept", interface["extra"])
                self.metadata.write_text(content, encoding="utf-8")
                self.validate("", success=True)

    def test_ordinary_yaml_around_the_interface_is_accepted(self):
        metadata = self.metadata.read_text(encoding="utf-8")
        for content in (f"---\n{metadata}", f"# Codex\n--- # settings\n{metadata}", f"\ufeff---\n{metadata}... # done\n# end\n",
                        f"policy:\n  products:\n    - codex\n\n# Codex\n    -\n      chat\n{metadata}",
                        f"products:\n- codex\n{metadata}",
                        f"dependencies:\n  tools:\n    - type: mcp\n      value: 'docs:\n        all'\n    - \"a: b\"\n{metadata}"):
            with self.subTest(content=content):
                self.metadata.write_text(content, encoding="utf-8")
                self.validate("", success=True)
        for content in (metadata.replace("  short", "---\n  short"), f"---\n---\n{metadata}", f"{metadata}...\nmore: text\n",
                        f"{metadata}---\n", metadata.replace("  short", "- codex\n  short"),
                        metadata.replace("  short", "  - codex\n  short"), f"products:\n  - \"codex\n{metadata}",
                        f"tools:\n  - type: mcp\n    value: 'docs\n{metadata}"):
            with self.subTest(content=content):
                self.metadata.write_text(content, encoding="utf-8")
                self.assertIn("Invalid YAML", self.validate(""))

    def test_multi_line_metadata_still_has_to_be_valid(self):
        first_keys = self.metadata.read_text(encoding="utf-8").partition("  default_prompt:")[0]
        for value, message in ((">-", "missing non-empty interface.default_prompt"),
                               (">-\n    [TODO: write\n    a prompt]", "TODO"),
                               ('"Use $router', "Unterminated"),
                               ("Use $router\n    then: play it.", "Unsupported"),
                               ("Use $router: play it.", "Unsupported"),
                               (">-\n      Use $router\n    and play it.", "indentation")):
            with self.subTest(value=value):
                self.metadata.write_text(f"{first_keys}  default_prompt: {value}\n", encoding="utf-8")
                self.assertIn(message, self.validate(""))

    def test_labels_of_external_links_are_not_local_paths(self):
        url = "https://github.com/example/game/blob/main/scripts/start.py"
        for link in (f"[scripts/start.py]({url})", f"[`scripts/start.py`](<{url}>)",
                     f"[references/start.md]({url} 'Source')", f"[run [scripts/start.py]](//example.test/start)",
                     f"[scripts/start.py][source]\n\n[Source]: {url}", f"[scripts/start.py][]\n\n[scripts/start.py]: {url}",
                     f"[scripts/start.py]\n\n[scripts/start.py]: {url}"):
            with self.subTest(link=link):
                self.validate(link, success=True)

    def test_local_paths_beside_external_links_are_still_checked(self):
        (self.skill / "references").mkdir()
        (self.skill / "references/guide.md").touch()
        for link in ("[source](https://example.test/scripts/other.py) and `scripts/start.py`",
                     "`scripts/start.py` or [scripts/other.py](https://example.test/other.py)",
                     "[start](scripts/start.py)", "[scripts/start.py](references/guide.md)",
                     "[scripts/start.py](references/guide.md)\n\n[scripts/start.py]: https://example.test",
                     "[scripts/start.py][guide]\n\n[guide]: references/guide.md"):
            with self.subTest(link=link):
                self.assertIn("scripts/start.py", self.validate(link))
