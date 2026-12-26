"""Test the evaluator with clean builds and intentionally broken disposable copies."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts/evaluate_gameplay.py"
FERRY = ROOT / "skills/godot4-gdscript/assets/night-ferry"


class EvaluatorCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="play trial ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def evaluate(self, *args, code=0, **env):
        run = subprocess.run([sys.executable, "-B", CLI, *args], cwd=self.root,
                             env={**os.environ, **env}, capture_output=True,
                             encoding="utf-8", timeout=230)
        if run.returncode != code:
            logs = [path.read_text(encoding="utf-8", errors="replace")[-2000:]
                    for path in self.root.glob("*/*/*/*.log")]
            self.fail(f"Expected exit {code}, got {run.returncode}\n" + run.stdout + run.stderr + "\n".join(logs))
        return run.stdout

    def replay(self, game, artifact, name, status, **env):
        out = self.root / name
        output = self.evaluate(game, artifact, "--out", out, code=int(status != "pass"), **env)
        plan = json.loads((out / "qa.json").read_text(encoding="utf-8"))
        self.assertEqual(len(plan["checks"]), 1 if game == "night-ferry" else 2)
        for check in plan["checks"]:
            self.assertIn(status.upper() + " " + check["id"], output)
        return out / plan["runId"]


class GameplayTests(EvaluatorCase):
    def test_tasks_and_unavailable_runtime(self):
        tasks = json.loads(self.evaluate("--prompts"))
        self.assertEqual(set(tasks), {"night-ferry", "relay", "flame-dodge"})
        self.assertTrue(all(isinstance(prompt, str) and prompt.strip() for prompt in tasks.values()))
        first = self.replay("night-ferry", FERRY, "missing", "not-run", GODOT_BIN="")
        report = first / "night-ferry/result.json"
        original = report.read_bytes()
        self.evaluate("night-ferry", FERRY, "--out", first.parent, code=2, GODOT_BIN="")
        self.assertEqual(original, report.read_bytes())

    def test_reject_wrong_input_and_nested_output(self):
        source = self.root / "candidate"
        shutil.copytree(FERRY, source)
        self.evaluate("relay", source, "--out", self.root / "bad", code=2)
        self.evaluate("night-ferry", source, "--out", source / "bad", code=2)
        self.assertFalse((source / "bad").exists())

    def test_revision_uses_case_sensitive_relative_names(self):
        source = self.root / "game"
        (source / "board").mkdir(parents=True)
        # Both case folding and sorting by path components change this digest.
        for name in ("board/arrow.svg", "board/HUD.svg", "board.gd", "project.godot"):
            (source / name).write_bytes(name.encode())
        folder = self.replay("night-ferry", source, "digest", "not-run", GODOT_BIN="")
        plan = json.loads((folder.parent / "qa.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["revision"], "0d5665fb6430169762c198d3cec0055d6162ebcfd7d084f020adf4829ee071a4")

    def test_candidate_tests_cannot_collide_with_evaluator(self):
        source = self.root / "game"
        (source / "Tests").mkdir(parents=True)
        (source / "project.godot").write_text("project", encoding="utf-8")
        (source / "Tests/check.gd").write_text("candidate", encoding="utf-8")
        first = self.replay("night-ferry", source, "before", "not-run", GODOT_BIN="")
        self.assertEqual("candidate", (source / "Tests/check.gd").read_text(encoding="utf-8"))
        (source / "Tests/check.gd").unlink()
        second = self.replay("night-ferry", source, "after", "not-run", GODOT_BIN="")
        revisions = [json.loads((folder.parent / "qa.json").read_text(encoding="utf-8"))["revision"]
                     for folder in (first, second)]
        self.assertEqual(*revisions)

    @unittest.skipUnless(os.environ.get("GODOT_BIN"), "set GODOT_BIN and provide a display")
    def test_import_in_disposable_project_before_play(self):
        game = self.root / "ferry"
        shutil.copytree(FERRY, game)
        icon = game / "HUD.svg"
        icon.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16">'
                        '<path d="M0 16L8 0H16Z" fill="gold"/></svg>', encoding="utf-8")
        scene = game / "main.tscn"
        source = scene.read_text(encoding="utf-8").replace("load_steps=2", "load_steps=3")
        source = source.replace('[node name="NightFerry"',
                                '[ext_resource type="Texture2D" path="res://HUD.svg" id="2_hint"]\n\n'
                                '[node name="NightFerry"')
        scene.write_text(source + '\n[node name="Hint" type="Sprite2D" parent="."]\n'
                         'position = Vector2(310, 70)\ntexture = ExtResource("2_hint")\n', encoding="utf-8")
        self.replay("night-ferry", game, "svg", "pass")
        self.assertFalse((game / ".godot").exists())
        self.assertFalse((game / "HUD.svg.import").exists())

        icon.write_text("<svg", encoding="utf-8")
        result = self.replay("night-ferry", game, "broken", "fail") / "night-ferry"
        self.assertIn("HUD.svg", (result / "import.log").read_text(encoding="utf-8"))
        self.assertFalse((result / "play.log").exists())

    @unittest.skipUnless(os.environ.get("GODOT_BIN"), "set GODOT_BIN and provide a display")
    def test_fork_loss_despite_passing_northern_route(self):
        game = self.root / "project"
        shutil.copytree(FERRY, game)
        # An evaluator must supply its own assertions, even if the submission replaces them.
        candidate = game / "tests/check.gd"
        candidate.write_text("invalid candidate test")
        both = self.replay("night-ferry", game, "both", "pass") / "night-ferry"
        self.assertNotEqual((both / "fork.png").read_bytes(), (both / "play.png").read_bytes())
        self.assertNotEqual((both / "fork.png").read_bytes(), (both / "blocked.png").read_bytes())
        self.assertEqual(candidate.read_text(), "invalid candidate test")
        rules = game / "voyage.gd"
        rules.write_text(rules.read_text().replace("REEFS := [", "REEFS := [Vector2i(2, 3), "))
        folder = self.replay("night-ferry", game, "north-only", "fail")
        log = (folder / "night-ferry/play.log").read_text(encoding="utf-8")
        self.assertIn("north lanterns=3 boat=(6, 2)", log)
        self.assertIn("All lanterns must unlock the port via south", log)


@unittest.skipUnless(os.environ.get("GAMEPLAY_WEB") == "1", "opt in to Chromium")
class WebObservationTests(EvaluatorCase):
    canvas = """
        <meta name="viewport" content="width=device-width">
        <canvas id="game-canvas" width="256" height="64"></canvas>
        <script>
        const ctx = document.querySelector('canvas').getContext('2d');
        const gradient = ctx.createLinearGradient(0, 0, 256, 0);
        gradient.addColorStop(0, 'red');
        gradient.addColorStop(1, 'blue');
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, 256, 64);
        </script>"""

    def build(self, html, name="game"):
        game = self.root / name
        (game / "assets").mkdir(parents=True)
        (game / "index.html").write_text('<link rel="icon" href="data:,">' + html, encoding="utf-8")
        return game

    def test_missing_diagnostics_is_not_a_gameplay_failure(self):
        folder = self.replay("relay", self.build("<body>Loading</body>"), "timeout", "not-run")
        for mode in ("keyboard", "touch"):
            result = json.loads((folder / f"relay-{mode}/result.json").read_text(encoding="utf-8"))
            self.assertRegex(result["observed"].lower(), r"timeout.*diagnostics|diagnostics.*timeout")

    def test_relay_missing_elapsed_is_not_run_but_invalid_elapsed_fails(self):
        for clock, status in (("", "not-run"), (", elapsed: 'bad'", "fail")):
            with self.subTest(clock=clock):
                game = self.build("""
                    <div id="score-value">0</div><div id="status-line">Collect relays</div>
                    <div id="timer-value">00:00</div>
                    <script>window.__THREE_GAME_DIAGNOSTICS__ = {frame: 3, score: 0, complete: false%s}</script>
                    """ % clock, f"relay-{status}")
                folder = self.replay("relay", game, status, status)
                for mode in ("keyboard", "touch"):
                    path = folder / f"relay-{mode}"
                    if status == "not-run":
                        result = json.loads((path / "result.json").read_text(encoding="utf-8"))
                        self.assertIn("elapsed", result["observed"])
                    else:
                        self.assertIn("Invalid clock", (path / "play.log").read_text(encoding="utf-8"))

    def test_relay_checks_score_before_requesting_player_position(self):
        for sample, status, message in (
            ("score: 1", "fail", "1 !== 0"),
            ("score: 0, player: {}", "not-run", "player.position"),
            ("score: 0, player: {position: {z: 0}}", "not-run", "player.position.x"),
            ("score: 0, player: {position: {x: 0}}", "not-run", "player.position.z"),
        ):
            with self.subTest(sample=sample):
                name = message if status == "not-run" else "bad-score"
                game = self.build(self.canvas + """
                    <div id="score-value">0</div><div id="status-line">Collect relays</div>
                    <div id="timer-value">00:00</div><button id="touch-stick">Steer</button>
                    <script>
                    const d = window.__THREE_GAME_DIAGNOSTICS__ = {frame: 3, elapsed: 0, complete: false, %s};
                    function tick() { d.frame++; requestAnimationFrame(tick); }
                    tick();
                    </script>""" % sample, f"game-{name}")
                folder = self.replay("relay", game, name, status)
                for mode in ("keyboard", "touch"):
                    path = folder / f"relay-{mode}"
                    if status == "fail":
                        self.assertIn(message, (path / "play.log").read_text(encoding="utf-8"))
                    else:
                        self.assertIn(message, json.loads((path / "result.json").read_text(encoding="utf-8"))["observed"])

    def test_missing_positions_cannot_prove_the_game_was_paused(self):
        game = self.build(self.canvas + """
            <div id="menu"><button autofocus data-intent="start">Next</button>
              <button data-intent="resume" hidden>Resume</button></div>
            <div id="hud">HUD</div><button id="btn-pause">Pause</button>
            <div id="touch-controls"><button id="touch-stick">Move</button><button id="btn-throw">Throw</button></div>
            <script>
            const find = selector => document.querySelector(selector);
            const touch = !!navigator.maxTouchPoints;
            find('#touch-controls').hidden = !touch;
            const d = window.__THREE_GAME_DIAGNOSTICS__ = {
              frame: 3, screen: 'title', phase: 'play', team: 'flares', elapsed: 0,
              inputMode: touch ? 'touch' : 'keyboard', cameraMode: touch ? 'behind' : 'side',
              player: {hasBall: true, position: {x: 0, z: 0}}, ball: {mode: 'held', ownerTeam: 0},
            };
            function tick() { d.frame++; if (d.screen === 'match') d.elapsed++; requestAnimationFrame(tick); }
            tick();
            const screens = ['teamSelect', 'versus', 'match'];
            const resume = find('[data-intent="resume"]');
            find('[data-intent="start"]').onclick = () => {
              d.screen = screens.shift();
              find('#menu').hidden = d.screen === 'match';
            };
            function toggle() {
              const paused = d.screen === 'match';
              d.screen = paused ? 'paused' : 'match';
              find('#menu').hidden = resume.hidden = !paused;
              if (paused) delete d.player.position;
            }
            function move() { d.player.position.x = -1; }
            function charge() { d.player.charge = 0.5; }
            function shoot() { d.ball.mode = 'shot'; }
            find('#btn-pause').onclick = resume.onclick = toggle;
            find('#touch-stick').ontouchstart = move;
            find('#btn-throw').ontouchstart = charge;
            find('#btn-throw').ontouchend = shoot;
            window.onkeydown = e => ({KeyA: move, Escape: toggle, KeyJ: charge})[e.code]?.();
            window.onkeyup = e => { if (e.code === 'KeyJ') shoot(); };
            </script>""")
        folder = self.replay("flame-dodge", game, "missing-position", "not-run")
        for mode in ("keyboard", "touch"):
            result = json.loads((folder / f"flame-dodge-{mode}/result.json").read_text(encoding="utf-8"))
            self.assertIn("player.position", result["observed"])

    def test_flame_names_missing_diagnostics(self):
        for field in ("phase", "inputMode", "cameraMode", "player"):
            with self.subTest(field=field):
                game = self.build("""
                    <div id="menu"><button autofocus data-intent="start">Next</button></div>
                    <div id="hud">HUD</div><div id="touch-controls">Touch</div>
                    <script>
                    const touch = !!navigator.maxTouchPoints;
                    document.querySelector('#touch-controls').hidden = !touch;
                    const d = window.__THREE_GAME_DIAGNOSTICS__ = {
                      frame: 3, screen: 'title', phase: 'play', team: 'flares', elapsed: 0,
                      inputMode: touch ? 'touch' : 'keyboard', cameraMode: touch ? 'behind' : 'side',
                      player: {hasBall: true, position: {x: 0}},
                    };
                    delete d.%s;
                    const screens = ['teamSelect', 'versus', 'match'];
                    document.querySelector('button').onclick = () => d.screen = screens.shift();
                    </script>""" % field, f"game-{field}")
                folder = self.replay("flame-dodge", game, field, "not-run")
                for mode in ("keyboard", "touch"):
                    result = json.loads((folder / f"flame-dodge-{mode}/result.json").read_text(encoding="utf-8"))
                    self.assertIn(field, result["observed"])

    def test_flame_waits_for_menu_progress_before_pressing_again(self):
        game = self.build("""
            <div id="menu"><button autofocus data-intent="start">Next</button></div>
            <div id="hud">HUD</div><div id="touch-controls">Touch</div>
            <script>
            const d = window.__THREE_GAME_DIAGNOSTICS__ = { frame: 0, screen: 'title' };
            document.querySelector('#touch-controls').hidden = !navigator.maxTouchPoints;
            const screens = ['teamSelect', 'versus', 'match'];
            let pending = false;
            function tick() { d.frame++; requestAnimationFrame(tick); }
            tick();
            document.querySelector('button').onclick = () => {
              if (pending) { console.error('repeated activation'); return; }
              pending = true;
              const start = d.frame;
              function advance() {
                if (d.frame - start < 20) return requestAnimationFrame(advance);
                pending = false;
                d.screen = screens.shift();
                if (d.screen !== 'match') return;
                d.inputMode = navigator.maxTouchPoints
                  ? "broken-input Can't open display" : 'broken-input ERR_MODULE_NOT_FOUND';
                setTimeout(() => d.phase = 'play', 300);
              }
              advance();
            };
            </script>""")
        folder = self.replay("flame-dodge", game, "transition", "fail")
        for mode in ("keyboard", "touch"):
            log = (folder / f"flame-dodge-{mode}/play.log").read_text(encoding="utf-8")
            self.assertNotIn("repeated activation", log)
            self.assertIn("broken-input", log)

    def test_incompatible_menu_order_identifies_the_adapter(self):
        game = self.build("""
            <div id="menu"><button autofocus data-intent="start">Next</button></div>
            <script>
            const d = window.__THREE_GAME_DIAGNOSTICS__ = { frame: 3, screen: 'title' };
            document.querySelector('button').onclick = () => d.screen = 'match';
            </script>""")
        folder = self.replay("flame-dodge", game, "mismatch", "fail")
        for mode in ("keyboard", "touch"):
            log = (folder / f"flame-dodge-{mode}/play.log").read_text(encoding="utf-8")
            self.assertIn("adapter", log)
            self.assertIn("teamSelect", log)

    def test_visible_disabled_menu_control_fails(self):
        game = self.build("""
            <div id="menu"><button autofocus data-intent="start" aria-disabled="true">Next</button></div>
            <script>window.__THREE_GAME_DIAGNOSTICS__ = {frame: 3, screen: 'title'}</script>""")
        self.replay("flame-dodge", game, "disabled", "fail")

    def test_unobserved_menu_is_not_run(self):
        game = self.build("""
            <div id="menu"></div>
            <script>window.__THREE_GAME_DIAGNOSTICS__ = {frame: 3, screen: 'title'}</script>""")
        folder = self.replay("flame-dodge", game, "missing", "not-run")
        for mode in ("keyboard", "touch"):
            result = json.loads((folder / f"flame-dodge-{mode}/result.json").read_text(encoding="utf-8"))
            self.assertIn("adapter", result["observed"])


@unittest.skipUnless(os.environ.get("GAMEPLAY_WEB") == "1", "opt in to npm ci and Chromium")
class RelayTests(EvaluatorCase):
    """Each method is a separate CI job. List new methods in the web-gameplay matrix."""

    def setUp(self):
        super().setUp()
        self.game = self.root / "relay"
        self.npm = shutil.which("npm")
        create = ROOT / "skills/threejs-gameplay-systems/scripts/create_threejs_game.py"
        subprocess.run([sys.executable, "-B", create, self.game], check=True)
        subprocess.run([self.npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                       cwd=self.game, check=True, timeout=120)

    def build(self):
        subprocess.run([self.npm, "run", "build"], cwd=self.game, check=True, timeout=90)
        return self.game / "dist"

    def write(self, path, text):
        file = self.game / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def read(self, path):
        return (self.game / path).read_text(encoding="utf-8")

    def run_npm(self, *command, code=0, when_copied=None, then=None):
        """Run npm. Call `then` as soon as the copy under test holds the file `when_copied`."""
        copied = f".test-runs/*/*/{when_copied}"
        earlier = set(self.game.glob(copied))
        with subprocess.Popen([self.npm, *command], cwd=self.game, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding="utf-8", errors="replace") as run:
            while when_copied and not set(self.game.glob(copied)) - earlier:
                if run.poll() is not None:
                    self.fail(f"{when_copied} was never copied\n{run.stdout.read()}")
                time.sleep(0.002)
            if then:
                then()
            output, _ = run.communicate(timeout=240)
        self.assertEqual(run.returncode, code, output)
        return output

    def project_files(self):
        """Everything in the project except installed packages and the folders of the runs."""
        return {path.relative_to(self.game).as_posix(): path.read_bytes() for top in self.game.iterdir()
                if top.name not in ("node_modules", ".test-runs")
                for path in ([top] if top.is_file() else top.rglob("*")) if path.is_file()}

    def last_run(self):
        return max(self.game.glob(".test-runs/*/*"), key=lambda folder: folder.parent.name)

    def reject(self, *cases):
        for name, path, before, after, message in cases:
            with self.subTest(name=name):
                script = self.game / "src" / path
                original = script.read_text(encoding="utf-8")
                self.assertIn(before, original)
                script.write_text(original.replace(before, after), encoding="utf-8")
                try:
                    folder = self.replay("relay", self.build(), name, "fail")
                    for mode in ("keyboard", "touch"):
                        log = (folder / f"relay-{mode}/play.log").read_text(encoding="utf-8")
                        self.assertIn(message, log)
                finally:
                    script.write_text(original, encoding="utf-8")

    def test_release(self):
        subprocess.run([self.npm, "run", "test:rules"], cwd=self.game, check=True, timeout=60)
        healthy = self.replay("relay", self.build(), "healthy", "pass")
        for mode in ("keyboard", "touch"):
            path = healthy / f"relay-{mode}"
            self.assertNotEqual((path / "penultimate.png").read_bytes(), (path / "finish.png").read_bytes())
        self.reject(("debug", "systems/DebugTools.ts", "!import.meta.env.DEV || ", "",
                     "Relay tuning panel exposed"))

    def test_starter_specs(self):
        subprocess.run([self.npm, "run", "verify:visual"], cwd=self.game, check=True, timeout=420)

    def test_fixed_copy(self):
        """Edit the project between the desktop and mobile tests of one run."""
        write, read, npm = self.write, self.read, self.run_npm
        write("dist/older.txt", "older")
        write("test-results/older.txt", "older")
        write(".env.development", "VITE_WORD=development\n")
        write(".env.production", "VITE_WORD=production\n")
        main = read("src/main.ts")
        write("src/main.ts", main + "\ndocument.body.dataset.word = import.meta.env.VITE_WORD;\n")
        project = self.project_files()
        npm("run", "verify:release")
        self.assertEqual(self.project_files(), project)
        self.assertEqual(len(list(self.last_run().glob("test-results/*/canvas.json"))), 2)
        bundle = "".join(path.read_text(encoding="utf-8") for path in self.last_run().glob("dist/assets/*.js"))
        self.assertIn('"production"', bundle.replace("`", '"'))

        config = read("vite.config.ts")
        write("vite.config.ts", config.replace(
            "defineConfig({", "defineConfig({\n  resolve: { alias: { '@': path.resolve('src') } },", 1))
        inputs = {
            ".env.development": ("VITE_WORD=before\n", "VITE_WORD=after\n"),
            "src/word.ts": ("export const word = 'before';", "export const word = 'after';"),
            "tests/word.json": ('"before"', '"after"'),
            "tests/shared.txt": ("before", "after"),
        }
        for path, (before, _) in inputs.items():
            write(path, before)
        write("tests/removed.txt", "before")
        write(".env.local", "OTHER=mine\n")
        # Vite guards package files that only a stylesheet requests.
        write("src/probe.css", "@font-face { src: url('three/examples/fonts/helvetiker_regular.typeface.json') }")
        write("src/probe.ts", """
            import css from './probe.css?inline';
            export { word } from '@/word';
            export const setting = import.meta.env.VITE_WORD;
            const url = css.match(/url\\(["']?([^"')]+)/)[1];
            export const packageFile = await (await fetch(url)).text();
        """)
        write("tests/copy.spec.ts", """
            import { existsSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
            import { expect, test } from '@playwright/test';
            test('one version', async ({ page }) => {
              const expected = JSON.parse(readFileSync(new URL('./word.json', import.meta.url), 'utf8'));
              await page.goto('/');
              const { word, setting, packageFile } =
                await page.evaluate(async (url) => ({ ...await import(url) }), '/src/probe.ts');
              for (const [path, text] of Object.entries(EDITS)) writeFileSync(`${PROJECT}/${path}`, text);
              rmSync('${PROJECT}/tests/removed.txt', { force: true });
              await page.waitForTimeout(1000);
              expect({ word, setting, expected }).toEqual({ word: 'before', setting: 'before', expected: 'before' });
              expect(packageFile).toContain('glyphs');
              expect(existsSync('.env.development')).toBe(false);
              for (const path of ['tests/shared.txt', 'tests/removed.txt', '.env.local']) writeFileSync(path, 'from the run');
              expect(word).toMatchSnapshot('word.txt');
            });
        """.replace("EDITS", json.dumps({path: after for path, (_, after) in inputs.items()}))
           .replace("${PROJECT}", self.game.as_posix()))

        npm("test", "--", "tests/copy.spec.ts", "--update-snapshots")
        self.assertEqual({path: read(path) for path in inputs}, {path: after for path, (_, after) in inputs.items()})
        self.assertFalse((self.game / "tests/removed.txt").exists())
        self.assertEqual(read(".env.local"), "OTHER=mine\n")
        self.assertEqual((self.last_run() / "tests/shared.txt").read_text(encoding="utf-8"), "from the run")
        baselines = "tests/copy.spec.ts-snapshots"
        self.assertFalse((self.game / baselines).exists())
        shutil.copytree(self.last_run() / baselines, self.game / baselines)
        accepted = sorted((self.game / baselines).iterdir())
        self.assertEqual([path.read_text(encoding="utf-8") for path in accepted], ["before", "before"])

        for path, (before, _) in inputs.items():
            write(path, before)
        accepted[0].write_text("other", encoding="utf-8")
        npm("test", "--", "tests/copy.spec.ts", code=1)
        self.assertEqual(accepted[0].read_text(encoding="utf-8"), "other")
        self.assertTrue(list(self.last_run().glob("test-results/*/word-actual.txt")))

        game = self.game.resolve()
        for folder in (str(game), game.as_posix()):
            self.assertIn("Total: 2 tests", npm("test", "--", "tests/copy.spec.ts", "--list",
                                                "--config", f"{folder}/playwright.config.ts"))
        for folder in (".", "..", "../..", str(game), str(game.parent)):
            self.assertIn("must be a folder inside", npm("test", "--", "--list", f"--output={folder}", code=1))
        self.assertIn("npm test --", npm("exec", "--", "playwright", "test", "--list", code=1))
        for option in ("--only-changed", "--last-failed"):
            self.assertIn("Name the test files instead", npm("test", "--", option, code=1))

    def test_copy_results(self):
        """A run changes nothing in the project. All that it used and wrote stays together in a folder of its own."""
        self.write("tests/light.spec.ts", """
            import { writeFileSync } from 'node:fs';
            import { test } from '@playwright/test';
            test('writes files', () => {
              for (const name of ['shared', 'moved', 'removed']) writeFileSync(`tests/${name}.txt`, 'from the run');
            });
        """)
        light = ("test", "--", "tests/light.spec.ts", "--project=desktop-chrome")
        settings = self.read("playwright.config.ts")
        self.write("playwright.config.ts",
                   settings.replace("testDir: './tests',", "testDir: './tests',\n  outputDir: './dist/evidence',"))
        vite = self.read("vite.config.ts")

        def check(name, *command, holds, edit=None, when_copied=None, code=0):
            """Run a command, make the user's edit meanwhile and expect only that edit in the project."""
            expected = {}

            def then():
                if edit:
                    edit()
                expected.update(self.project_files())

            with self.subTest(name):
                earlier = set(self.game.glob(".test-runs/*"))
                output = self.run_npm(*command, code=code, when_copied=when_copied, then=then)
                self.assertEqual(self.project_files(), expected)
                folder, = set(self.game.glob(".test-runs/*")) - earlier
                for path in holds:
                    self.assertTrue((folder / self.game.name / path).is_file(), f"{path} is missing\n{output}")
                return output

        for name in ("shared", "removed"):
            self.write(f"tests/{name}.txt", "before")
        self.write("approved.txt", "approved earlier")
        self.write("artifacts/mine.txt", "mine")
        self.write("dist/index.html", "older build")
        self.write("dist/evidence/older.txt", "older evidence")
        for number in range(3000):
            self.write(f"zz/{number}.txt", "")

        def edit_tests():
            self.write("tests/shared.txt", "mine")
            (self.game / "tests/removed.txt").unlink()
            # A move keeps the older time of the file.
            (self.game / "approved.txt").rename(self.game / "tests/moved.txt")

        check("edits while files are being copied", *light, when_copied="tests/shared.txt", edit=edit_tests,
              holds=["tests/shared.txt", "tests/moved.txt", "tests/removed.txt", "dist/evidence/.last-run.json"])
        shutil.rmtree(self.game / "zz")

        check("another build during a release check", "run", "verify:release", when_copied="dist/index.html",
              edit=lambda: self.write("dist/index.html", "newer build"),
              holds=["dist/index.html", "dist/evidence/.last-run.json"])

        # Vite has already copied public/ when this plugin stops the build.
        self.write("public/level.json", "unfinished")
        self.write("vite.config.ts", vite.replace("[keepBuildWithRun]", "[keepBuildWithRun, { name: 'stop',"
                                                  " generateBundle() { this.error('stopped halfway'); } }]", 1))
        output = check("a build that fails halfway", "run", "verify:release", code=1, holds=["dist/level.json"])
        self.assertIn("stopped halfway", output)

        def build_to(folder, empty):
            self.write("vite.config.ts", vite.replace("  build: {", f"  build: {{\n    outDir: '{folder}',"
                                                                    f" emptyOutDir: {empty},", 1))

        self.write("build/older.txt", "from an older build")
        for folder in ("build", "../site"):
            build_to(folder, "false")
            check(f"a build in {folder}", "run", "verify:release",
                  holds=[f"{folder}/index.html", f"{folder}/level.json", "dist/evidence/.last-run.json",
                         "build/older.txt"])

        self.write("site/mine.txt", "mine")
        for folder in ("../../site", "../../../site", (self.game / "site").as_posix()):
            build_to(folder, "true")
            output = check(f"a build in {folder}", "run", "verify:release", code=1, holds=[])
            self.assertIn("build.outDir", output)
        self.assertFalse((self.game / ".test-runs/site").exists())

        check("results in artifacts", *light, "--output=artifacts", holds=["artifacts/.last-run.json"])

    def test_score_painting(self):
        release = self.build()
        # Same release and score text. Change only how Chromium paints the digit.
        # The digit sits outside the narrow strong. Its overflow clips the digit
        # only when strong itself establishes the absolute containing block.
        absolute_score = """
            .hud-metric:first-child { position: relative }
            .hud-metric:first-child strong { width: 24px; overflow: hidden }
            #score-value { position: absolute; left: 44px; top: 24px }
        """
        for name, css, status in (
            ("transparent-score", "#score-value { color: transparent }", "fail"),
            ("boxless-score", "#score-value { display: contents }", "pass"),
            ("escaping-score", absolute_score, "pass"),
            ("clipped-score", absolute_score + ".hud-metric:first-child strong { position: relative }", "fail"),
        ):
            with self.subTest(name=name):
                dist = shutil.copytree(release, self.root / f"build-{name}")
                index = dist / "index.html"
                html = index.read_text(encoding="utf-8")
                self.assertIn("</head>", html)
                style = f"<style>{css}</style>"
                index.write_text(html.replace("</head>", style + "</head>"), encoding="utf-8")
                folder = self.replay("relay", dist, name, status)
                if status == "fail":
                    for mode in ("keyboard", "touch"):
                        log = (folder / f"relay-{mode}/play.log").read_text(encoding="utf-8")
                        self.assertIn("Starting score", log)

    def test_completion(self):
        self.reject(
            ("late", "rules/relay.ts", "run.score >= data.relays.length",
             "run.score > data.relays.length", "Completion must match"),
            # Custom hints are legal. Only the seventh pickup shows completion too soon.
            ("early", "systems/Hud.ts", "complete ? 'Relay grid online' : 'Collect relays'",
             "complete || score === 7 ? 'Relay grid online' : score ? 'Keep going' : 'Collect relays'",
             "Early completion HUD at pickup 7"),
            ("stale", "systems/Hud.ts", "Relay grid online", "Collect relays", "Completion HUD"),
        )

    def test_clock_and_score(self):
        self.reject(
            ("early-clock", "rules/relay.ts", "if (!run.complete) run.elapsedSteps += 1;",
             "if (run.score < 7) run.elapsedSteps += 1;", "Clock did not advance from score 7 to 8"),
            ("stalled-clock", "rules/relay.ts", "if (!run.complete) run.elapsedSteps += 1;",
             "if (!run.complete && run.score !== 3) run.elapsedSteps += 1;",
             "Clock did not advance from score 3 to 4"),
            ("stale-timer", "systems/Hud.ts", "this.setText(this.timerValue, ",
             "this.setText(this.timerValue, !complete ? '00:00' : ", "Relay timer HUD at frame"),
            ("hidden-score", "systems/Hud.ts", "this.setText(this.scoreValue,",
             "this.scoreValue.style.opacity = score === 7 ? '0' : '1'; this.setText(this.scoreValue,",
             "Visible score at pickup 7"),
            ("distant-pickup", "rules/relay.ts", "const reach = data.playerRadius + data.relayRadius;",
             "const reach = run.score === 0 ? 4 : data.playerRadius + data.relayRadius;",
             "Score changed away from the expected relay"),
        )
