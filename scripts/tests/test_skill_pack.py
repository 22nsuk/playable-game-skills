"""Exercise the public pack commands in an isolated mixed-engine checkout."""

import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ".threejs-game-skills-managed"


def find_bash():
    # System32's bash.exe starts WSL, which expands "$1" before the script sees it.
    git = shutil.which("git") if os.name == "nt" else None
    for folder in Path(git).parents if git else ():
        if (folder / "bin/bash.exe").is_file():
            return str(folder / "bin/bash.exe")
    return shutil.which("bash") or "bash"


BASH = find_bash()


class SkillPackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="game pack ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.skills = self.root / "skills"
        self.skills.mkdir()
        (self.root / "scripts").mkdir()
        for name in ("install.sh", "scripts/check-scripts.sh", "scripts/check-python-syntax.py",
                     "scripts/validate-skills.sh", "scripts/validate_skills.py"):
            shutil.copy2(ROOT / name, self.root / name)

    def skill(self, name, body=""):
        folder = self.skills / name
        (folder / "agents").mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {folder.name}\ndescription: Test skill\n---\n{body}\n", encoding="utf-8")
        (folder / "agents/openai.yaml").write_text(
            f'interface:\n  display_name: Test\n  short_description: Test skill\n  default_prompt: "Use ${folder.name}"\n',
            encoding="utf-8")
        return folder

    def command(self, *args, success=True):
        result = subprocess.run(args, cwd=self.root, text=True, capture_output=True)
        output = result.stdout + result.stderr
        self.assertEqual(success, result.returncode == 0, output)
        return output

    def validate(self, target="skills", success=True):
        return self.command(sys.executable, "-B", "scripts/validate_skills.py", target, success=success)

    def install(self, *options, success=True):
        # Set all destinations inside the shell, including when Bash runs in WSL.
        return self.command(BASH, "-c", """
            export CODEX_HOME="$PWD/home/codex" CLAUDE_SKILLS_DIR="$PWD/home/claude"
            export AGENTS_SKILLS_DIR="$PWD/home/agents" ANTIGRAVITY_SKILLS_DIR="$PWD/home/antigravity"
            bash install.sh """ + shlex.join(options), success=success)

    def test_description_opens_with_a_sentence_that_fits_a_short_listing(self):
        skill = self.skill("router")
        document = (skill / "SKILL.md").read_text(encoding="utf-8")
        for description, success in (
                ("a" * 159 + ".", True), ("a" * 160 + ".", False), ("a" * 161, False),
                ("Test Godot 4.x games. " + "More detail. " * 20, True), ("a" * 170 + ". Short.", False)):
            with self.subTest(description=description):
                (skill / "SKILL.md").write_text(document.replace("Test skill", description), encoding="utf-8")
                output = self.validate(success=success)
                self.assertEqual(not success, "open with a sentence" in output)

    def test_mixed_pack_and_single_skill(self):
        self.skill("router", "Use `$godot-qa`, `game-director` and `../godot-qa/SKILL.md`.")
        self.skill("game-director", "See `godot-qa/references/checks.md` and `$router`. "
                   "Use `lil-gui` and `src/assets/player.png`.\n```\n`godot-example`\n```")
        qa = self.skill("godot-qa")
        (qa / "references").mkdir()
        (qa / "references/checks.md").write_text("ok", encoding="utf-8")
        self.assertEqual(3, self.validate().count("OK   "))
        self.assertEqual("OK   game-director", self.validate("skills/game-director").strip())
        self.install("--all", "--agents", "--antigravity")
        for target in ("codex/skills", "claude", "agents", "antigravity"):
            installed = self.root / "home" / target
            self.assertEqual(3, self.validate(installed).count("OK   "))
            for path in self.skills.rglob("*"):
                if path.is_file():
                    self.assertEqual(path.read_bytes(), (installed / path.relative_to(self.skills)).read_bytes())

    @unittest.skipUnless(os.name == "posix", "requires POSIX directory permissions")
    def test_read_only_source_supports_install_replace_and_prune(self):
        source = self.skill("alpha")
        self.skill("beta")
        target = self.root / "home/agents"
        folders = (source, source / "agents")
        try:
            (source / "SKILL.md").chmod(0o444)
            for folder in folders:
                folder.chmod(0o555)
            for options in ((), ("--force",)):
                self.install("--agents", *options)
                for folder in folders:
                    self.assertEqual(0o555, folder.stat().st_mode & 0o777)
                    installed = target / folder.relative_to(self.skills)
                    self.assertTrue(installed.stat().st_mode & 0o200)
                self.assertEqual(0, (target / "alpha/SKILL.md").stat().st_mode & 0o222)
        finally:
            for folder in folders:
                folder.chmod(0o755)
        shutil.rmtree(source)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())
        self.assertEqual([], list(target.glob(".install.*")))

    @unittest.skipUnless(os.name == "posix", "requires POSIX directory permissions")
    def test_all_targets_clean_up_read_only_retired_directories(self):
        source = self.skill("alpha", "old")
        self.skill("beta")
        self.install("--all")
        codex = self.root / "home/codex/skills"
        claude = self.root / "home/claude"
        external = self.root / "external"
        external.mkdir()
        external.chmod(0o555)
        self.addCleanup(external.chmod, 0o755)

        for operation in ("--force", "--prune-managed"):
            with self.subTest(operation=operation):
                old = codex / "alpha/agents"
                (old / "link").symlink_to(external, target_is_directory=True)
                old.chmod(0o555)
                if operation == "--force":
                    self.skill("alpha", "new")
                else:
                    shutil.rmtree(source)
                self.install("--all", operation)
                self.assertEqual(0o555, external.stat().st_mode & 0o777)
                for target in (codex, claude):
                    self.assertEqual([], list(target.glob(".install.*")))
                    manifest = target / ".threejs-game-skills-managed"
                    if operation == "--force":
                        self.assertEqual(["alpha", "beta"], manifest.read_text().splitlines())
                        self.assertEqual((source / "SKILL.md").read_bytes(), (target / "alpha/SKILL.md").read_bytes())
                    else:
                        self.assertEqual(["beta"], manifest.read_text().splitlines())
                        self.assertFalse((target / "alpha").exists())

    def test_package_and_template_names_are_not_implicit_skills(self):
        (self.root / "package.json").write_text('{"name":"threejs-game-skills"}', encoding="utf-8")
        gameplay = self.skill("threejs-gameplay-systems")
        template = gameplay / "assets/threejs-vite-game"
        template.mkdir(parents=True)
        (template / "package.json").write_text('{"name":"threejs-vite-game"}', encoding="utf-8")
        self.skill("threejs-director", "Use `threejs-vite-game` from `threejs-game-skills`.")
        self.validate()
        self.validate("skills/threejs-director")
        for name in ("threejs-game-skills", "threejs-vite-game"):
            with self.subTest(name=name):
                self.skill("threejs-director", f"Use `${name}`.")
                self.assertIn("Unknown sibling", self.validate(success=False))

    def test_resource_directory_links_require_actual_directories(self):
        router = self.skill("router")
        for kind in ("assets", "scripts", "references"):
            with self.subTest(kind=kind):
                self.skill("game-ui", f"[Resources](../router/{kind}/)")
                self.assertIn("sibling", self.validate(success=False))
                (router / kind).touch()
                self.assertIn("sibling", self.validate(success=False))
                (router / kind).unlink()
                (router / kind).mkdir()
                self.validate()

    def test_sibling_paths_include_the_entire_filename(self):
        router = self.skill("router")
        assets = router / "assets"
        assets.mkdir()
        for name in ("얼음 골렘.png", "ice golem.png", "얼음.png", "golem (blue).png"):
            (assets / name).touch()
        self.skill("game-ui", """
Use `../router/assets/ice golem.png` and `skills/router/assets/얼음 골렘.png`.
See [ice](../router/assets/ice%20golem.png) and [blue](<../router/assets/golem (blue).png>).
See [blue](../router/assets/golem%20(blue).png "Sprite") and [ice](../router/assets/얼음.png?v=1).
See [blue](../router/assets/golem (blue).png) and [ice]( ../router/assets/ice%20golem.png (Sprite)).
See [blue](../router/assets/golem%20\\(blue\\).png) and [ice]( ../router/assets/ice%20golem.png ).
Read [the skill](../router/SKILL.md#usage). Also see router/assets/얼음.png.
../router/assets/ice golem.png
[sprite](../router/assets/얼음 골렘.png)
```
skills/router/assets/golem (blue).png
```
""")
        self.validate()
        self.validate("skills/game-ui")

    def test_markdown_destinations_resolve_the_same_file_in_both_link_styles(self):
        assets = self.skill("router") / "assets"
        assets.mkdir()
        sprite = assets / "ice giant.png"
        links = (
            "[ice]( ../router/assets/ice%20giant.png )",
            '![ice](\n  <../router/assets/ice giant.png?v=1#top> "Sprite")',
            "[ice][sprite]\n\n[sprite]: <../router/assets/ice giant.png>",
            "[ice][sprite]\n\n> [sprite]: <../router/assets/ice giant.png>",
            "![sprite][]\n\n[sprite]:\n  ../router/assets/ice%20giant.png (Sprite)",
            "[ice](\t../router/assets/ice%20giant.png?x=1#sprite 'Title') and `../router/SKILL.md`",
        )
        sprite.touch()
        for link in links:
            with self.subTest(link=link, exists=True):
                self.skill("game-ui", link)
                self.validate()
        sprite.unlink()
        (assets / "ice").touch()
        for link in links:
            with self.subTest(link=link, exists=False):
                self.skill("game-ui", link)
                error = "Invalid or missing sibling resource: router/assets/ice giant.png"
                self.assertIn(error, self.validate("skills/game-ui", success=False))

    def test_existing_prefix_does_not_hide_a_missing_sibling_resource(self):
        router = self.skill("router")
        assets = router / "assets"
        assets.mkdir()
        (assets / "ice").touch()
        for reference, resource in (
            ("`../router/assets/없는.png`", "assets/없는.png"),
            ("../router/assets/없는.png", "assets/없는.png"),
            ("`../router/assets/ice giant.png`", "assets/ice giant.png"),
            ("../router/assets/ice giant.png", "assets/ice giant.png"),
            ("[ice](../router/assets/ice%20giant.png)", "assets/ice giant.png"),
            ("[ice](../router/assets/ice giant.png)", "assets/ice giant.png"),
            ("`../router/SKILL.md.bak`", "SKILL.md.bak"),
            ("../router/SKILL.md.bak", "SKILL.md.bak"),
            ("[backup](skills/router/SKILL.md.bak)", "SKILL.md.bak"),
            ("[missing](../router/assets/ice%20(giant).png)", "assets/ice (giant).png"),
            ("`router/assets/ice+blue.png`", "assets/ice+blue.png"),
            ("[escape](../router/assets/%2e%2e/SKILL.md)", "assets/../SKILL.md"),
            ("[escape]: <../router/assets/%2e%2e/SKILL.md>", "assets/../SKILL.md"),
            ("[ok]( ../router/assets/ice ) and `../router/assets/ice giant.png`", "assets/ice giant.png"),
            ("See items[0]: `../router/assets/ice giant.png`", "assets/ice giant.png"),
        ):
            with self.subTest(reference=reference):
                self.skill("game-ui", reference)
                self.assertIn(f"Invalid or missing sibling resource: router/{resource}", self.validate(success=False))

    def test_unqualified_project_paths_do_not_require_a_skill(self):
        self.skill("game-director", """
Use `my-game/scripts/player.gd`, `mygame/scripts/player.gd` and `game-demo/assets/icon.png`.
```
my-game/references/controls.md
```
""")
        self.validate()
        self.validate("skills/game-director")

    def test_invalid_sibling_references(self):
        self.skill("router")
        self.skill("godot-qa")
        for reference in ("../game-missing/references/checks.md", "../missing/SKILL.md",
                          "../missing/assets/", "skills/missing/scripts/", "../missing/references/",
                          "../missing/assets/icon.png", "skills/missing/scripts/check.py",
                          "../my-game/scripts/player.gd", "godot-qa/scripts/player.gd",
                          "godot-qa/assets/missing.glb", "skills/router/scripts/missing.py",
                          "router/references/missing.md", "`$missing`", "`godot-missing`", "`game-missing`"):
            with self.subTest(reference=reference):
                self.skill("game-director", reference)
                self.assertIn("sibling", self.validate(success=False))

    def test_optional_codex_validator_receives_pack_and_single_skill_targets(self):
        self.skill("router")
        self.skill("game-ui")
        validator = self.root / "codex/skills/.system/skill-creator/scripts/quick_validate.py"
        validator.parent.mkdir(parents=True)
        validator.write_text('import sys\nfrom pathlib import Path\nprint("checked", Path(sys.argv[1]).name)\n',
                             encoding="utf-8")
        command = 'CODEX_HOME="$PWD/codex" bash scripts/validate-skills.sh '
        pack = self.command(BASH, "-c", command + "skills")
        self.assertIn("checked router", pack)
        self.assertIn("checked game-ui", pack)
        single = self.command(BASH, "-c", command + "skills/router")
        self.assertIn("checked router", single)
        self.assertNotIn("checked game-ui", single)

    def test_empty_and_grouped_packs_fail_before_install_or_prune(self):
        self.validate(success=False)
        self.install("--agents", "--prune-managed", success=False)
        self.skill("game-director")
        self.skill("engines/godot-qa")
        self.assertIn("engines", self.validate(success=False))
        self.install("--agents", "--prune-managed", success=False)
        self.assertFalse((self.root / "home").exists())

    def test_all_skipped_does_not_stop_other_targets_or_claim_user_skills(self):
        self.skill("router")
        codex = self.root / "home/codex/skills"
        (codex / "router").mkdir(parents=True)
        (codex / "router/mine").touch()
        self.assertNotIn("unbound variable", self.install("--all"))
        manifest = codex / ".threejs-game-skills-managed"
        self.assertEqual(b"", manifest.read_bytes())
        self.assertTrue((self.root / "home/claude/router/SKILL.md").is_file())

        # Pruning the last managed skill also yields an empty manifest.
        retired = self.skill("retired")
        self.install("--codex")
        shutil.rmtree(retired)
        for file in (manifest, codex / f"{MANIFEST}.ids"):
            file.write_bytes(file.read_bytes().replace(b"\n", b"\r\n"))
        self.assertNotIn("unbound variable", self.install("--all", "--prune-managed"))
        self.assertFalse((codex / "retired").exists())
        self.assertTrue((codex / "router/mine").is_file())
        self.assertEqual(b"", manifest.read_bytes())

    def interrupt_install(self, when, *options, how="exit", then=""):
        """Stop once at a step: mv "fail"s, the shell "exit"s, or it gets the named signal.

        On a "full" disk, the failed run cannot move the new copy away either.
        With "then", cleaning up after that step is killed at another one.
        """
        output = self.command(BASH, "-c", """
            export AGENTS_SKILLS_DIR="$PWD/home/agents"
            interrupt_at() {
                if [[ "$INTERRUPT" == "$1" ]]; then
                    local how="$HOW"
                    INTERRUPT="$THEN" HOW=KILL THEN=""
                    [[ "$how" != full ]] || FULL=true
                    echo "interrupted at $1" >&2
                    case "$how" in
                        fail|full) return 42 ;;
                        exit) exit 77 ;;
                        *) sh -c 'kill -s "$0" "$PPID"; sleep 1' "$how" ;;
                    esac
                fi
            }
            mv() {
                local src="${@: -2:1}" dst="${@: -1}"
                if [[ "$FULL$src$dst" == "true$AGENTS_SKILLS_DIR/alpha$AGENTS_SKILLS_DIR/.install."* ]]; then
                    return 42
                fi
                if [[ "$dst" == "$AGENTS_SKILLS_DIR/alpha" ]]; then interrupt_at before || return; fi
                if [[ "$src" == "$AGENTS_SKILLS_DIR/alpha" ]]; then interrupt_at released || return; fi
                if [[ "$src$INTERRUPT" == "$AGENTS_SKILLS_DIR/alphacopied" ]]; then
                    cp -R "$src" "$dst"
                    interrupt_at copied || return
                fi
                if [[ "$src$INTERRUPT" == "$AGENTS_SKILLS_DIR/alphaleaving" ]]; then
                    mkdir "$dst"
                    cp -R "$src"/.threejs-* "$src"/notes* "$dst"
                    [[ ! -p "$src/channel" ]] || mkfifo "$dst/channel"
                    interrupt_at leaving || return
                fi
                if [[ "$dst$INTERRUPT" == "$AGENTS_SKILLS_DIR/alphafilled" ]]; then
                    cp -R "$src" "$dst"
                    interrupt_at filled || return
                fi
                if [[ "$dst$INTERRUPT" == "$AGENTS_SKILLS_DIR/alphalanded" ]]; then
                    mkdir "$dst"
                    cp -R "$src"/.threejs-* "$dst"
                    interrupt_at landed || return
                fi
                if [[ "$dst$INTERRUPT" == "$AGENTS_SKILLS_DIR/alphastarted" ]]; then
                    mkdir "$dst"
                    cp -R "$src/agents" "$dst"
                    head -c 9 "$src/SKILL.md" > "$dst/SKILL.md"
                    interrupt_at started || return
                fi
                if [[ "$src$INTERRUPT" == "$AGENTS_SKILLS_DIR/alpharemoving" ]]; then
                    cp -R "$src" "$dst"
                    command rm -r "$src/SKILL.md" "$src"/.threejs-*
                    interrupt_at removing || return
                fi
                if [[ "$src$INTERRUPT" == "$AGENTS_SKILLS_DIR/alphaemptied" ]]; then
                    cp -R "$src" "$dst"
                    command rm -rf "$src"/* "$src"/.threejs-*
                    interrupt_at emptied || return
                fi
                command mv "$@" || return 1
                if [[ "$dst" == "$AGENTS_SKILLS_DIR/alpha" ]]; then interrupt_at after || return; fi
                if [[ "$src" == "$AGENTS_SKILLS_DIR/alpha" ]]; then interrupt_at pruned || return; fi
                if [[ "$dst" == "$AGENTS_SKILLS_DIR/"*.cleanup.alpha.* ]]; then interrupt_at committed || return; fi
            }
            rmdir() {
                # Bash 3.2 exits when "command" fails here, even if the caller handles it.
                env rmdir "$@" || return 1
                if [[ "$1" == "$AGENTS_SKILLS_DIR/alpha/"* ]]; then interrupt_at cleaned; fi
            }
            export -f interrupt_at mv rmdir
            INTERRUPT="$1" HOW="$2" THEN="$3" FULL="" bash install.sh --agents "${@:4}"
        """, "test", when, how, then, *options, success=False)
        for step in filter(None, (when, then)):
            self.assertIn(f"interrupted at {step}", output)
        return self.root / "home/agents"

    def managed(self, target):
        return (target / MANIFEST).read_text().splitlines()

    def entries(self, target):
        # A kill leaves its staging directory behind.
        return {path.name for path in target.iterdir() if not path.name.startswith(".install.")}

    def older_install(self, target, *forced):
        """Do what installers without ids did: copy plain folders and rewrite the list of names."""
        names = {name for name in self.managed(target) if (target / name).is_dir()}
        for name in forced:
            shutil.rmtree(target / name)
            shutil.copytree(self.skills / name, target / name)
        (target / MANIFEST).write_bytes("".join(f"{name}\n" for name in sorted(names.union(forced))).encode())

    def test_stopped_replacement_puts_the_previous_folder_back(self):
        target = self.root / "home/agents"
        for when, how, managed in (("before", "fail", False), ("before", "TERM", True),
                                   ("after", "fail", True), ("after", "exit", False)):
            with self.subTest(when=when, how=how, managed=managed):
                self.skill("alpha", "old")
                if managed:
                    self.install("--agents")
                else:
                    (target / "alpha").mkdir(parents=True)
                (target / "alpha/mine").touch()
                self.skill("alpha", "new")
                self.interrupt_install(when, "--force", how=how)
                self.assertTrue((target / "alpha/mine").is_file())
                self.assertEqual([], list(target.glob(".install.*")))
                self.assertEqual([], list(target.glob("*.previous.*")))

                self.install("--agents")
                self.assertTrue((target / "alpha/mine").is_file())
                self.assertEqual(["alpha"] if managed else [], self.managed(target))
                self.assertEqual([], list(target.rglob("*.pending.*")))
                self.install("--agents", "--force")
                self.assertIn("new", (target / "alpha/SKILL.md").read_text())
                self.assertFalse((target / "alpha/mine").exists())
                self.assertEqual({"alpha", MANIFEST, f"{MANIFEST}.ids"}, {path.name for path in target.iterdir()})
                shutil.rmtree(target)

    def test_next_run_restores_the_previous_folder_after_a_kill(self):
        source = self.skill("alpha", "old")
        self.skill("beta")
        self.install("--agents")
        target = self.root / "home/agents"
        (target / "alpha/mine").touch()
        self.interrupt_install("before", "--force", how="KILL")
        self.assertFalse((target / "alpha").exists())
        output = self.install("--agents")
        self.assertTrue((target / "alpha/mine").is_file(), output)
        self.assertIn("Restored previous skill", output)
        self.assertEqual(["alpha", "beta"], self.managed(target))
        self.assertEqual([], [*target.glob("*.p*.alpha.*"), *target.glob("alpha/*.pending.*")])
        shutil.rmtree(source)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())

    def test_next_run_reports_the_previous_folder_while_its_path_is_taken(self):
        self.skill("alpha", "old")
        self.install("--agents")
        target = self.root / "home/agents"
        (target / "alpha/mine").touch()
        self.interrupt_install("before", "--force", how="KILL")
        (target / "alpha").mkdir()
        (target / "alpha/other").touch()
        for options in ((), ("--prune-managed",)):
            output = self.install("--agents", *options)
            kept, = target.glob("*.previous.*")
            self.assertIn(kept.name, output)
            self.assertTrue((kept / "mine").is_file())
            self.assertTrue((target / "alpha/other").is_file())
            self.assertEqual([], self.managed(target))
        shutil.rmtree(target / "alpha")
        self.install("--agents")
        self.assertTrue((target / "alpha/mine").is_file())
        self.assertEqual([], [*target.glob("*.p*.alpha.*"), *target.glob("alpha/*.pending.*")])

    def test_a_copy_of_the_old_folder_never_stands_in_for_it(self):
        target = self.root / "home/agents"
        # Python cannot delete a Git Bash pipe on Windows.
        remove = lambda path: self.command(BASH, "-c", f"rm -rf {path}")
        self.addCleanup(remove, "home")
        for when in ("copied", "leaving"):
            for how in ("KILL", "fail"):
                with self.subTest(when=when, how=how):
                    remove("home")
                    self.skill("alpha", "old")
                    self.install("--agents")
                    (target / "alpha/mine").touch()
                    (target / "alpha/notes").write_text("first")
                    self.command(BASH, "-c", "mkfifo home/agents/alpha/channel")
                    self.interrupt_install(when, "--force", how=how)
                    (target / "alpha/notes").write_text("second")
                    self.install("--agents")
                    self.assertTrue((target / "alpha/mine").is_file())
                    self.assertEqual("second", (target / "alpha/notes").read_text())
                    self.assertEqual(["alpha"], self.managed(target))
                    self.assertEqual([], [*target.glob("*.p*.alpha.*"), *target.glob("alpha/*.pending.*")])
                    aside, = target.glob(".install.*/unfinished")
                    self.assertEqual("first", (aside / "notes").read_text())
                    remove("home/agents/alpha")
                    self.install("--agents")
                    self.assertTrue((target / "alpha/SKILL.md").is_file())

    def test_both_folders_stay_when_each_lacks_something(self):
        self.skill("alpha")
        self.install("--agents")
        notes = self.root / "home/agents/alpha/notes"
        notes.write_text("first")
        target = self.interrupt_install("leaving", "--force", how="KILL")
        notes.write_text("fi")
        output = self.install("--agents")
        kept, = target.glob("*.previous.*")
        self.assertIn("may have left this folder incomplete", output)
        self.assertIn(kept.name, output)
        self.assertEqual("first", (kept / "notes").read_text())
        self.assertEqual("fi", notes.read_text())
        self.assertTrue((target / "alpha/SKILL.md").is_file())

    def test_unfinished_replacement_gives_way_to_the_previous_folder(self):
        target = self.root / "home/agents"
        for when in ("landed", "started", "removing"):
            for how in ("KILL", "fail", "full"):
                for managed in (True, False):
                    with self.subTest(when=when, how=how, managed=managed):
                        shutil.rmtree(target, ignore_errors=True)
                        self.skill("alpha", "old")
                        self.install("--agents")
                        if not managed:
                            for record in target.glob(".threejs-*"):
                                record.unlink()
                            (target / "alpha" / f"{MANIFEST}.id").unlink()
                        (target / "alpha/mine").touch()
                        self.skill("alpha", "new")
                        self.interrupt_install(when, "--force", how=how)
                        for _ in range(2):
                            output = self.install("--agents")
                            self.assertTrue((target / "alpha/mine").is_file(), output)
                            self.assertIn("old", (target / "alpha/SKILL.md").read_text())
                            self.assertEqual(["alpha"] if managed else [], self.managed(target))
                        self.assertEqual([], [*target.glob("*.p*.alpha.*"), *target.glob("alpha/*.pending.*")])
                        self.install("--agents", "--force")
                        self.assertIn("new", (target / "alpha/SKILL.md").read_text())

    def test_unfinished_first_copy_is_installed_again(self):
        target = self.root / "home/agents"
        self.skill("alpha")
        for when in ("landed", "started"):
            for how in ("KILL", "fail", "full"):
                with self.subTest(when=when, how=how):
                    shutil.rmtree(target, ignore_errors=True)
                    self.interrupt_install(when, how=how)
                    output = self.install("--agents")
                    self.assertIn("Test skill", (target / "alpha/SKILL.md").read_text(), output)
                    self.assertEqual(["alpha"], self.managed(target))
                    self.assertIn("Skipping", self.install("--agents"))
                    self.assertEqual({"alpha", MANIFEST, f"{MANIFEST}.ids"}, self.entries(target))

    def test_edits_to_an_unfinished_copy_are_kept(self):
        target = self.root / "home/agents"
        for when, options in (("landed", ()), ("landed", ("--force",))):
            with self.subTest(when=when, options=options):
                shutil.rmtree(target, ignore_errors=True)
                self.skill("beta")
                self.skill("alpha")
                if options:
                    self.install("--agents")
                self.interrupt_install(when, *options, how="KILL")
                (target / "alpha/edit").touch()
                output = self.install("--agents")
                self.assertTrue((target / "alpha/SKILL.md").is_file(), output)
                self.assertEqual(["alpha", "beta"], self.managed(target))
                edit, = target.glob(".install.*/unfinished/edit")
                self.assertIn(edit.parents[1].name, output)

    def test_unrecognized_part_of_a_folder_is_reported(self):
        target = self.root / "home/agents"
        self.skill("alpha")
        for when, options in (("started", ()), ("started", ("--force",)), ("removing", ("--force",))):
            with self.subTest(when=when, options=options):
                shutil.rmtree(target, ignore_errors=True)
                if options:
                    self.install("--agents")
                self.interrupt_install(when, *options, how="KILL")
                (target / "alpha/edit").touch()
                self.assertIn("may have left this folder incomplete", self.install("--agents"))
                self.assertTrue((target / "alpha/edit").is_file())
                self.assertEqual([], self.managed(target))
                self.assertEqual(len(options), len(list(target.glob("*.previous.*"))))

    def test_edits_to_a_finished_copy_stay_in_place(self):
        target = self.root / "home/agents"
        for options in ((), ("--force",)):
            with self.subTest(options=options):
                shutil.rmtree(target, ignore_errors=True)
                self.skill("alpha", "old")
                if options:
                    self.install("--agents")
                self.skill("alpha", "new")
                self.interrupt_install("filled", *options, how="KILL")
                (target / "alpha/SKILL.md").write_text("local edit")
                for _ in range(2):
                    self.install("--agents")
                    self.assertEqual("local edit", (target / "alpha/SKILL.md").read_text())
                    self.assertEqual(["alpha"], self.managed(target))
                self.assertEqual(len(options), len(list(target.glob("*.previous.*"))))

    def test_recovery_can_be_interrupted_too(self):
        target = self.root / "home/agents"
        for first, how, then, second in (("after", "exit", "removing", None), ("before", "KILL", "", "landed"),
                                         ("before", "KILL", "", "started"), ("before", "fail", "landed", None),
                                         ("landed", "KILL", "", "emptied"), ("removing", "KILL", "", "emptied")):
            for again in ("KILL", "fail") if second else (None,):
                with self.subTest(first=first, then=then or second, again=again):
                    shutil.rmtree(target, ignore_errors=True)
                    self.skill("alpha", "old")
                    self.install("--agents")
                    (target / "alpha/mine").touch()
                    self.skill("alpha", "new")
                    self.interrupt_install(first, "--force", how=how, then=then)
                    if second:
                        self.interrupt_install(second, how=again)
                    for _ in range(2):
                        output = self.install("--agents")
                        self.assertTrue((target / "alpha/mine").is_file(), output)
                        self.assertIn("old", (target / "alpha/SKILL.md").read_text())
                        self.assertEqual(["alpha"], self.managed(target))
                    self.assertEqual([], [*target.glob("*.p*.alpha.*"), *target.glob("alpha/*.pending.*")])

    def test_previous_folder_returns_whatever_it_held(self):
        self.skill("alpha")
        target = self.root / "home/agents"
        for how in ("KILL", "fail"):
            with self.subTest(how=how):
                shutil.rmtree(target, ignore_errors=True)
                (target / "alpha").mkdir(parents=True)
                self.interrupt_install("started", "--force", how=how)
                self.install("--agents")
                self.assertEqual([], list((target / "alpha").iterdir()))
                self.assertEqual([], list(target.glob("*.previous.*")))

    def test_original_equal_to_the_new_copy_stays_when_it_cannot_be_moved(self):
        self.skill("alpha")
        target = self.root / "home/agents"
        shutil.copytree(self.skills / "alpha", target / "alpha")
        for how in ("fail", "KILL"):
            with self.subTest(how=how):
                self.interrupt_install("released", "--force", how=how)
                self.assertTrue((target / "alpha/SKILL.md").is_file())
                self.assertIn("Skipping", self.install("--agents"))
                self.assertEqual([], self.managed(target))

    def test_unfinished_prune_puts_the_whole_skill_back(self):
        source = self.skill("alpha")
        self.skill("beta")
        self.install("--agents")
        shutil.rmtree(source)
        target = self.interrupt_install("removing", "--prune-managed", how="KILL")
        output = self.install("--agents")
        self.assertTrue((target / "alpha/SKILL.md").is_file(), output)
        self.install("--agents", "--prune-managed")
        self.assertEqual({"beta", MANIFEST, f"{MANIFEST}.ids"}, self.entries(target))

    def test_only_the_replacing_run_deletes_the_previous_folder(self):
        for when in ("after", "committed"):
            with self.subTest(when=when):
                source = self.skill("alpha", "old")
                self.skill("beta")
                self.install("--agents")
                self.skill("alpha", "new")
                target = self.interrupt_install(when, "--force", how="KILL")
                kept, = target.glob("*.previous.*")
                (kept / "edit").touch()
                (target / "alpha/edit").touch()
                for _ in range(2):
                    output = self.install("--agents")
                    self.assertTrue((kept / "edit").is_file(), output)
                    self.assertEqual(1, output.count(kept.name))
                    self.assertTrue((target / "alpha/edit").is_file())
                    self.assertIn("new", (target / "alpha/SKILL.md").read_text())
                    self.assertEqual(["alpha", "beta"], self.managed(target))

                shutil.rmtree(source)
                self.install("--agents", "--prune-managed")
                self.assertFalse((target / "alpha").exists())
                self.assertTrue((kept / "edit").is_file())
                shutil.rmtree(kept)
                self.assertNotIn("alpha", self.install("--agents"))
                self.assertEqual({"beta", MANIFEST, f"{MANIFEST}.ids"}, self.entries(target))
                shutil.rmtree(target)

    def test_later_runs_keep_what_a_killed_prune_set_aside(self):
        source = self.skill("alpha")
        self.skill("beta")
        self.install("--agents")
        shutil.rmtree(source)
        target = self.interrupt_install("committed", "--prune-managed", how="KILL")
        kept, = target.glob("*.previous.*")
        kept.rename(self.root / "moved")
        kept.mkdir()
        (kept / "unrelated").touch()
        for options in ((), ("--prune-managed",)):
            output = self.install("--agents", *options)
            self.assertTrue((kept / "unrelated").is_file(), output)
            self.assertEqual(1, output.count(kept.name))
            self.assertFalse((target / "alpha").exists())
            self.assertEqual(["beta"], self.managed(target))
        shutil.rmtree(kept)
        self.assertNotIn("alpha", self.install("--agents"))
        self.assertEqual({"beta", MANIFEST, f"{MANIFEST}.ids"}, self.entries(target))

    def test_files_inside_markers_stay_and_stop_nothing(self):
        for when in ("before", "after", "committed"):
            with self.subTest(when=when):
                shutil.rmtree(self.root / "home", ignore_errors=True)
                source = self.skill("alpha")
                self.skill("beta")
                target = self.interrupt_install(when, how="KILL")
                markers = [*target.glob("*.alpha.*"), *target.glob("alpha/*.alpha.*")]
                self.assertEqual(1 if when == "before" else 2, len(markers))
                for marker in markers:
                    (marker / ".DS_Store").touch()
                for _ in range(2):
                    output = self.install("--agents")
                    left = [*target.glob("*.alpha.*/.DS_Store"), *target.glob("alpha/*.alpha.*/.DS_Store")]
                    self.assertEqual(len(markers), len(left))
                    # The record is kept without a word while the folder's own marker remains.
                    self.assertEqual(1, output.count(left[-1].parent.name))
                    self.assertEqual(1, output.count("Leaving this marker"))
                    self.assertEqual(["alpha", "beta"], self.managed(target))
                    self.assertTrue((target / "beta/SKILL.md").is_file())
                shutil.rmtree(source)
                self.install("--agents", "--prune-managed")
                self.assertFalse((target / "alpha").exists())
                self.assertEqual(1, self.install("--agents").count("Leaving this marker"))
                record, = target.glob("*.alpha.*")
                self.assertTrue((record / ".DS_Store").is_file())
                (record / ".DS_Store").unlink()
                self.install("--agents")
                self.assertEqual({"beta", MANIFEST, f"{MANIFEST}.ids"}, self.entries(target))

    def test_leftover_marker_decides_nothing_about_later_changes(self):
        self.skill("alpha")
        self.install("--agents")
        target = self.root / "home/agents"
        (target / "alpha/first").touch()
        self.interrupt_install("before", "--force", how="KILL")
        record, = target.glob("*.pending.*")
        (record / ".DS_Store").touch()
        (target / "alpha").mkdir()
        (target / "alpha/other").touch()
        self.install("--agents")
        self.install("--agents", "--force")
        self.install("--agents")
        self.assertEqual(["alpha"], self.managed(target))

        (target / "alpha/second").touch()
        self.interrupt_install("before", "--force", how="KILL")
        output = self.install("--agents")
        self.assertTrue((target / "alpha/second").is_file(), output)
        self.assertEqual(["alpha"], self.managed(target))
        shutil.rmtree(target / "alpha")
        self.install("--agents")
        self.assertTrue((target / "alpha/first").is_file())
        self.assertEqual(1, len([*target.glob("*.alpha.*/.DS_Store")]))

    def test_leftover_marker_does_not_renew_ownership(self):
        source = self.skill("alpha")
        self.skill("beta")
        target = self.interrupt_install("committed", how="KILL")
        record, = target.glob("*.cleanup.*")
        (record / ".DS_Store").touch()
        self.install("--agents")
        moved = self.root / "moved"
        (target / "alpha").rename(moved)
        self.install("--agents")
        shutil.rmtree(target / "alpha")
        moved.rename(target / "alpha")
        shutil.rmtree(source)
        self.assertIn("No longer managing", self.install("--agents", "--prune-managed"))
        self.assertTrue((target / "alpha/SKILL.md").is_file())

    def test_stopped_prune_puts_the_skill_back(self):
        source = self.skill("alpha")
        self.skill("beta")
        self.install("--agents")
        shutil.rmtree(source)
        for how in ("fail", "KILL"):
            with self.subTest(how=how):
                target = self.interrupt_install("pruned", "--prune-managed", how=how)
                self.assertEqual(how == "fail", (target / "alpha/SKILL.md").is_file())
                self.install("--agents")
                self.assertTrue((target / "alpha/SKILL.md").is_file())
                self.assertEqual(["alpha", "beta"], self.managed(target))
        self.install("--agents", "--prune-managed")
        self.assertEqual({"beta", MANIFEST, f"{MANIFEST}.ids"}, self.entries(target))

    def test_prune_keeps_a_folder_that_took_a_managed_name(self):
        target = self.root / "home/agents"
        self.skill("beta")
        for replacement in ("unrelated", "installed elsewhere"):
            with self.subTest(replacement=replacement):
                source = self.skill("alpha")
                self.install("--agents", "--claude")
                moved = self.root / "moved"
                (target / "alpha").rename(moved)
                if replacement == "unrelated":
                    (target / "alpha").mkdir()
                else:
                    shutil.copytree(self.root / "home/claude/alpha", target / "alpha")
                mine = target / "alpha/mine"
                mine.touch()
                shutil.rmtree(source)
                output = self.install("--agents", "--prune-managed")
                self.assertTrue(mine.is_file(), output)
                self.assertIn("No longer managing", output)
                self.assertNotIn("alpha", self.install("--agents", "--prune-managed"))
                self.assertTrue(mine.is_file())
                self.assertTrue((moved / "SKILL.md").is_file())
                self.assertEqual(["beta"], self.managed(target))
                shutil.rmtree(moved)
                shutil.rmtree(target)

    def test_manifest_without_ids_can_be_upgraded_and_is_never_pruned_by_name(self):
        source = self.skill("alpha", "old")
        self.skill("beta")
        target = self.root / "home/agents"
        shutil.copytree(self.skills, target)
        (target / "retired").mkdir()
        (target / MANIFEST).write_text("alpha\nbeta\nretired\n", encoding="utf-8")
        self.skill("alpha", "new")
        for _ in range(2):
            output = self.install("--agents", "--prune-managed")
            self.assertTrue((target / "retired").is_dir(), output)
            self.assertRegex(output, r"Keeping unverified skill: .*/retired ")
            self.assertIn("old", (target / "alpha/SKILL.md").read_text())
            self.assertEqual(["alpha", "beta", "retired"], self.managed(target))

        self.install("--agents", "--force")
        self.assertIn("new", (target / "alpha/SKILL.md").read_text())
        shutil.rmtree(source)
        self.older_install(target)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())
        self.assertTrue((target / "retired").is_dir())
        (target / "retired").rmdir()
        self.assertNotIn("retired", self.install("--agents", "--prune-managed"))
        self.assertEqual(["beta"], self.managed(target))

    def test_older_installer_keeps_ids_usable_for_the_folders_it_left_alone(self):
        alpha = self.skill("alpha")
        beta = self.skill("beta")
        self.skill("router")
        self.install("--agents")
        target = self.root / "home/agents"
        self.older_install(target, "beta")
        shutil.rmtree(alpha)
        shutil.rmtree(beta)
        output = self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())
        self.assertTrue((target / "beta/SKILL.md").is_file())
        self.assertRegex(output, r"No longer managing .*/beta:")
        self.assertEqual(["router"], self.managed(target))

    def test_source_copied_from_an_installation_gets_its_own_id(self):
        source = self.skill("alpha")
        self.skill("beta")
        self.install("--agents")
        target = self.root / "home/agents"
        old = (target / "alpha" / f"{MANIFEST}.id").read_text()
        shutil.rmtree(source)
        shutil.copytree(target / "alpha", source)
        self.install("--agents", "--force")
        self.assertNotEqual(old, (target / "alpha" / f"{MANIFEST}.id").read_text())
        shutil.rmtree(source)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())

    @unittest.skipUnless(os.name == "posix", "requires POSIX links and permissions")
    def test_force_restores_links_and_replaces_read_only_folders(self):
        self.skill("alpha")
        target = self.root / "home/agents"
        external = self.root / "external"
        external.mkdir()
        (external / "mine").touch()
        target.mkdir(parents=True)
        (target / "alpha").symlink_to(external, target_is_directory=True)
        self.interrupt_install("before", "--force", how="fail")
        self.assertEqual(external, (target / "alpha").readlink())
        self.install("--agents", "--force")
        self.assertFalse((target / "alpha").is_symlink())
        self.assertTrue((external / "mine").is_file())

        shutil.rmtree(target)
        (target / "alpha/data").mkdir(parents=True)
        (target / "alpha/data/mine").touch()
        for folder in (target / "alpha/data", target / "alpha"):
            folder.chmod(0o555)
        self.install("--agents", "--force")
        self.assertEqual({"alpha", MANIFEST, f"{MANIFEST}.ids"}, {path.name for path in target.iterdir()})

    def test_interrupted_move_is_recovered_without_replacing_the_skill(self):
        self.skill("alpha")
        target = self.interrupt_install("after")
        local = target / "alpha/SKILL.md"
        local.write_bytes(b"local edit")
        self.install("--agents")
        self.assertEqual(b"local edit", local.read_bytes())
        self.assertEqual(["alpha"], (target / ".threejs-game-skills-managed").read_text().splitlines())
        self.assertEqual([], list(target.rglob("*.pending.*")))

    def test_interrupted_move_is_recovered_even_if_source_disappears(self):
        source = self.skill("alpha")
        self.skill("beta")
        target = self.interrupt_install("after")
        self.assertTrue((target / "alpha/SKILL.md").is_file())
        shutil.rmtree(source)
        self.install("--agents")
        manifest = target / ".threejs-game-skills-managed"
        self.assertEqual(["alpha", "beta"], manifest.read_text().splitlines())
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())
        self.assertEqual(["beta"], manifest.read_text().splitlines())

    def test_interrupted_move_never_claims_a_replacement(self):
        source = self.skill("alpha")
        self.skill("beta")
        for when, how in (("before", "exit"), ("before", "KILL"), ("after", "exit"), ("after", "KILL")):
            with self.subTest(when=when, how=how):
                target = self.interrupt_install(when, how=how)
                if when == "after":
                    shutil.rmtree(target / "alpha")
                shutil.copytree(source, target / "alpha")
                self.install("--agents")
                self.assertEqual(["beta"], (target / ".threejs-game-skills-managed").read_text().splitlines())
                self.assertEqual([], [*target.glob("*.pending.*"), *target.glob("alpha/*.pending.*")])
                shutil.rmtree(target)

    def test_interrupted_force_keeps_the_original_managed_folder(self):
        source = self.skill("alpha", "old")
        self.skill("beta")
        self.install("--agents")
        self.skill("alpha", "new")
        target = self.interrupt_install("released", "--force")
        self.install("--agents")
        self.assertIn("old", (target / "alpha/SKILL.md").read_text())
        self.assertEqual(["alpha", "beta"], (target / ".threejs-game-skills-managed").read_text().splitlines())
        shutil.rmtree(source)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())

    def test_interrupted_force_never_adopts_an_unmanaged_folder(self):
        self.skill("alpha")
        target = self.root / "home/agents"
        (target / "alpha").mkdir(parents=True)
        (target / "alpha/mine").touch()
        self.interrupt_install("released", "--force")
        self.install("--agents")
        self.assertTrue((target / "alpha/mine").is_file())
        self.assertEqual(b"", (target / ".threejs-game-skills-managed").read_bytes())

    def test_interrupted_force_drops_old_ownership_before_pruning(self):
        self.skill("beta")
        for when, how in (("released", "exit"), ("after", "KILL")):
            with self.subTest(when=when):
                source = self.skill("alpha")
                self.install("--agents")
                target = self.interrupt_install(when, "--force", how=how)
                shutil.rmtree(target / "alpha")
                shutil.copytree(source, target / "alpha")
                mine = target / "alpha/mine"
                mine.touch()
                shutil.rmtree(source)
                self.install("--agents", "--prune-managed")
                self.assertTrue(mine.is_file())
                self.assertEqual(["beta"], (target / ".threejs-game-skills-managed").read_text().splitlines())
                shutil.rmtree(target)

    def test_interrupted_marker_cleanup_keeps_committed_install(self):
        source = self.skill("alpha")
        self.skill("beta")
        self.interrupt_install("committed")
        target = self.interrupt_install("cleaned")
        manifest = target / ".threejs-game-skills-managed"
        self.assertEqual(["alpha"], manifest.read_text().splitlines())
        self.install("--agents")
        self.assertEqual(["alpha", "beta"], manifest.read_text().splitlines())
        self.assertEqual([], list(target.rglob("*.cleanup.*")))
        self.assertEqual([], list(target.rglob("*.pending.*")))
        shutil.rmtree(source)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())

    def test_interrupted_prune_protects_replacement_and_keeps_remaining_work(self):
        first = self.skill("alpha")
        second = self.skill("beta")
        self.skill("router")
        self.install("--agents")
        shutil.rmtree(first)
        shutil.rmtree(second)
        target = self.interrupt_install("released", "--prune-managed")
        manifest = target / ".threejs-game-skills-managed"
        self.assertEqual(["beta", "router"], manifest.read_text().splitlines())
        self.assertTrue((target / "alpha/SKILL.md").is_file())
        self.install("--agents")
        self.assertEqual(["alpha", "beta", "router"], manifest.read_text().splitlines())

        target = self.interrupt_install("pruned", "--prune-managed", how="KILL")
        self.assertFalse((target / "alpha").exists())
        self.assertEqual(["beta", "router"], manifest.read_text().splitlines())
        (target / "alpha").mkdir()
        mine = target / "alpha/mine"
        mine.touch()
        self.install("--agents")
        self.install("--agents", "--prune-managed")
        self.assertTrue(mine.is_file())
        self.assertFalse((target / "beta").exists())
        self.assertEqual(["router"], (target / ".threejs-game-skills-managed").read_text().splitlines())

    def test_overlapping_install_cannot_replace_a_targets_manifest(self):
        self.skill("alpha")
        target = self.root / "home/agents"
        (target / "alpha").mkdir(parents=True)
        mine = target / "alpha/mine"
        mine.touch()

        # Pause an all-skipped install at the final write. Run real installers
        # against both the same directory and an independent one at this point.
        output = self.command(BASH, "-c", """
            export AGENTS_SKILLS_DIR="$PWD/home/agents" CODEX_HOME="$PWD/home/codex"
            mv() {
                if [[ "${@: -1}" == "$AGENTS_SKILLS_DIR/.threejs-game-skills-managed" ]]; then
                    unset -f mv
                    bash install.sh --codex || return 1
                    if bash install.sh --agents --force; then echo "overlap succeeded"; fi
                fi
                command mv "$@"
            }
            export -f mv
            bash install.sh --agents
        """)
        self.assertNotIn("overlap succeeded", output)
        self.assertIn("Cannot lock", output)
        self.assertTrue(mine.is_file())
        self.assertTrue((self.root / "home/codex/skills/alpha/SKILL.md").is_file())
        self.install("--agents", "--force")
        self.assertEqual(["alpha"], (target / ".threejs-game-skills-managed").read_text().splitlines())

    def test_prune_keeps_skipped_collisions_and_names_from_earlier_installers(self):
        self.skill("router")
        owned = self.skill("godot-qa")
        skipped = self.skill("game-ui")
        target = self.root / "home/agents"
        local = target / "game-ui"
        local.mkdir(parents=True)
        (local / "mine").touch()
        (target / "legacy").mkdir()
        manifest = target / ".threejs-game-skills-managed"
        manifest.write_text("legacy\n../agents\n", encoding="utf-8")
        self.install("--agents")
        self.assertEqual(["godot-qa", "legacy", "router"], manifest.read_text().splitlines())
        shutil.rmtree(owned)
        shutil.rmtree(skipped)
        self.install("--agents")
        self.assertTrue((target / "godot-qa").is_dir())
        self.install("--agents", "--prune-managed")
        self.assertTrue((target / "legacy").is_dir())
        self.assertFalse((target / "godot-qa").exists())
        self.assertTrue((local / "mine").is_file())
        self.assertEqual(["legacy", "router"], manifest.read_text().splitlines())
        self.skill("game-ui")
        self.install("--agents", "--force")
        self.assertTrue((local / "SKILL.md").is_file())
        self.assertFalse((local / "mine").exists())
        self.assertEqual(["game-ui", "legacy", "router"], manifest.read_text().splitlines())

    def fail_gamma_copy(self, *options):
        # Simulate a copy error after some files have reached the destination.
        output = self.command(BASH, "-c", """
            rsync() {
                local src="${@: -2:1}" dst="${@: -1}"
                cp -R "$src". "$dst" || return 1
                if [[ "$src" == */gamma/ ]]; then
                    echo "simulated copy failure" >&2
                    return 1
                fi
            }
            export -f rsync
            AGENTS_SKILLS_DIR="$PWD/home/agents" bash install.sh --agents """ + shlex.join(options), success=False)
        self.assertIn("simulated copy failure", output)
        self.assertEqual([], list((self.root / "home/agents").glob(".install.*")))

    def test_partial_install_tracks_completed_copies_and_retries_failed_skill(self):
        retired = self.skill("retired")
        self.install("--agents")
        shutil.rmtree(retired)
        first = self.skill("alpha")
        skipped = self.skill("beta")
        self.skill("gamma")
        target = self.root / "home/agents"
        (target / "beta").mkdir(parents=True)
        (target / "beta/mine").touch()
        (target / "legacy").mkdir()
        manifest = target / ".threejs-game-skills-managed"
        manifest.write_bytes(b"retired\nlegacy")

        self.fail_gamma_copy("--prune-managed")
        self.assertTrue((target / "alpha/SKILL.md").is_file())
        self.assertTrue((target / "retired/SKILL.md").is_file())
        self.assertEqual(["alpha", "legacy", "retired"], manifest.read_text().splitlines())
        self.assertFalse((target / "gamma").exists())

        self.install("--agents")
        self.assertTrue((target / "gamma/SKILL.md").is_file())
        self.assertEqual(["alpha", "gamma", "legacy", "retired"], manifest.read_text().splitlines())
        shutil.rmtree(first)
        shutil.rmtree(skipped)
        self.install("--agents", "--prune-managed")
        self.assertFalse((target / "alpha").exists())
        self.assertFalse((target / "retired").exists())
        self.assertTrue((target / "legacy").is_dir())
        self.assertTrue((target / "beta/mine").is_file())
        self.assertEqual(["gamma", "legacy"], manifest.read_text().splitlines())

    def test_failed_forced_copy_preserves_existing_files(self):
        self.skill("alpha")
        self.skill("gamma")
        target = self.root / "home/agents"
        (target / "gamma").mkdir(parents=True)
        (target / "gamma/mine").touch()
        self.fail_gamma_copy("--force")
        self.assertTrue((target / "gamma/mine").is_file())
        self.assertFalse((target / "gamma/SKILL.md").exists())
        self.assertEqual(["alpha"], (target / ".threejs-game-skills-managed").read_text().splitlines())

    def test_new_helper_syntax_is_checked_automatically(self):
        folder = self.skill("router") / "scripts"
        folder.mkdir()
        for name, source in (("bad.py", "def ("), ("bad.sh", "if true; then"), ("bad.mjs", "const =")):
            with self.subTest(name=name):
                path = folder / name
                path.write_text(source, encoding="utf-8")
                self.assertIn(name, self.command(BASH, "scripts/check-scripts.sh", success=False))
                path.unlink()
