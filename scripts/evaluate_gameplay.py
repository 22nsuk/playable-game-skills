#!/usr/bin/env python3
"""Replay a trusted game artifact and produce a game-qa v1 evidence directory."""

import argparse
from contextlib import contextmanager, nullcontext
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import uuid

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "evals/gameplay/requests.json"
FERRY = ROOT / "skills/godot4-gdscript/assets/night-ferry"
QA = ROOT / "skills/game-qa/scripts/check_qa.py"
EXPECTED = {
    "night-ferry": "Rendered boat moves, invalid moves rejected, both forks finish, restart accepts input.",
    "relay": "Collect eight distinct relays with a live, accurate HUD timer. Show completion and stop the clock only at eight.",
    "flame-dodge": "Enter a match, move, pause, resume and release a charged shot.",
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def snapshot(source, dest, web):
    # Hash the same bytes we run. Exclude Godot caches and candidate tests.
    digest = hashlib.sha256()
    # Path ordering depends on the host. Sort the exact names in the digest.
    names = (file.relative_to(source).as_posix() for file in source.rglob("*"))
    for name in sorted(names):
        rel = Path(name)
        if not web and rel.parts[0].casefold() in (".godot", ".git", "tests"):
            continue
        file = source / rel
        if file.is_symlink() or file.resolve() != file:
            raise ValueError(f"linked input: {rel}")
        if file.is_dir():
            continue
        if not file.is_file():
            raise ValueError(f"unexpected input: {rel}")
        data = file.read_bytes()
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return digest.hexdigest()


class StaticBuild(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(build):
    handler = partial(StaticBuild, directory=str(build))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


def checks(game, url):
    if not url:
        return [dict(id=game, runtime="desktop", build="development", kind="play",
                     target="Godot 4 desktop, simulated keys", expected=EXPECTED[game])]
    return [dict(id=f"{game}-{mode}", runtime="web", build="release", kind="play", url=url,
                 target=f"Chromium {size} {mode}", expected=EXPECTED[game])
            for mode, size in (("keyboard", "1280x720"), ("touch", "390x844 emulated"))]


def godot_env(profile):
    # Import runs the editor, which also writes settings and caches outside user://.
    profile.mkdir()
    if sys.platform == "win32":
        return dict(os.environ, APPDATA=str(profile), LOCALAPPDATA=str(profile))
    if sys.platform == "darwin":
        return dict(os.environ, HOME=str(profile))
    # Preserve HOME for X11 authentication.
    return dict(os.environ, XDG_DATA_HOME=str(profile / "data"),
                XDG_CONFIG_HOME=str(profile / "config"), XDG_CACHE_HOME=str(profile / "cache"))


def import_godot(binary, build, folder):
    env = godot_env(build.parent / "editor")
    help_run = subprocess.run([binary, "--headless", "--help"], cwd=build.parent, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    if help_run.returncode or b"--editor" not in help_run.stdout:
        return dict(status="not-run", observed="Set GODOT_BIN to a Godot 4 editor with import support.")
    # Early Godot 4 editors (including 4.0.4) have no dedicated --import flag.
    flags = ["--import"] if b"--import " in help_run.stdout else ["--editor", "--quit"]
    cmd = [binary, "--headless", "--path", build, *flags]
    log = folder / "import.log"
    with log.open("wb") as stream:
        run = subprocess.run(cmd, cwd=build.parent, env=env, stdout=stream,
                             stderr=subprocess.STDOUT, timeout=60)
    # Godot can exit successfully even if an asset failed to import.
    if run.returncode or b"ERROR:" in log.read_bytes():
        return dict(status="fail", observed="Godot resource import failed. See import.log.")


def play(game, build, folder, check):
    env = None
    web = check["runtime"] == "web"
    if web:
        mode = check["id"].split("-")[-1]
        cmd = ["node", ROOT / "scripts/play_game.mjs", game, mode, check["url"], folder]
        controls = ("Steer between all eight relays" if game == "relay" else
                    "Start, select default team, enter, retreat, pause, resume, hold and release throw")
        controls += f" ({mode})"
    else:
        binary = os.environ.get("GODOT_BIN")
        if not binary:
            return dict(status="not-run", observed="Set GODOT_BIN to a Godot 4 executable and provide a display.")
        try:
            problem = import_godot(binary, build, folder)
        except (OSError, subprocess.TimeoutExpired) as error:
            return dict(status="not-run", observed=f"Godot import unavailable: {error}")
        if problem:
            return problem
        env = godot_env(build.parent / "player")
        cmd = [binary, "--audio-driver", "Dummy", "--path", build,
               "--script", "res://tests/check.gd", "--",
               folder / "play.png", folder / "fork.png", folder / "blocked.png"]
        controls = "Arrow keys through blocked moves, northern and southern solutions, R and Right"
    result = dict(command=subprocess.list2cmdline(list(map(str, cmd))), input=controls,
                  log="play.log", capture="play.png")
    log = folder / result["log"]
    try:
        with log.open("wb") as stream:
            run = subprocess.run(cmd, cwd=build.parent, env=env, stdout=stream,
                                 stderr=subprocess.STDOUT, timeout=100 if web else 40)
    except (OSError, subprocess.TimeoutExpired) as error:
        return dict(status="not-run", observed=str(error))
    output = log.read_text(encoding="utf-8", errors="replace").strip()
    if web and run.returncode == 2:
        reason = next((line for line in reversed(output.splitlines()) if line.startswith("NOT RUN: ")), "")
        return dict(status="not-run", observed=(reason.removeprefix("NOT RUN: ") or
                                              "Browser unavailable.") + " See play.log.")
    if not web and (run.returncode == 2 or re.match(
            r"^(?:Godot Engine v4\.[^\n]*\n+)?(?:ERROR: )?Can't open display(?:$|:)", output)):
        return dict(status="not-run", observed="Check the runtime installation and display. See play.log.")
    if run.returncode or (not web and "ERROR:" in output):
        return dict(status="fail", observed="Replay failed. See play.log and any failure capture.")
    if web:
        try:
            receipt = json.loads(output.splitlines()[-1])
            result.update(observed=receipt["observed"], verifiedUrl=receipt["verifiedUrl"])
        except (IndexError, KeyError, TypeError, ValueError):
            return dict(status="not-run", observed="Missing browser result. See play.log.")
    elif "PASS Night Ferry" in output and "Godot Engine v4." in output:
        result.update(observed="Boat moved on screen, both routes reached port, restart accepted movement.")
    else:
        return dict(status="not-run", observed="Missing Godot 4 result marker. See play.log.")
    return dict(result, status="pass")


def evaluate(game, source, out):
    web = game != "night-ferry"
    entry = "index.html" if web else "project.godot"
    if not (source / entry).is_file() or (web and not (source / "assets").is_dir()):
        raise ValueError(f"expected {'a Vite dist with assets and ' if web else ''}{entry} in input")
    if source == out or source in out.parents:
        raise ValueError("choose an output directory outside the input")
    with tempfile.TemporaryDirectory(prefix="game-eval-") as temp:
        build = Path(temp).resolve() / "game"
        revision = snapshot(source, build, web)
        if not web:
            (build / "tests").mkdir()
            shutil.copyfile(FERRY / "tests/check.gd", build / "tests/check.gd")
        out.mkdir(parents=True)
        with serve(build) if web else nullcontext() as url:
            plan = dict(version=1, runId=uuid.uuid4().hex, revision=revision, checks=checks(game, url))
            write_json(out / "qa.json", plan)
            for check in plan["checks"]:
                folder = out / plan["runId"] / check["id"]
                folder.mkdir(parents=True)
                result = play(game, build, folder, check)
                write_json(folder / "result.json", dict(result, runId=plan["runId"], revision=revision,
                                                        check=check))
    print(f"Evidence: {out / 'qa.json'}", flush=True)
    return subprocess.run([sys.executable, "-B", QA, out / "qa.json"]).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", nargs="?", choices=EXPECTED)
    parser.add_argument("artifact", nargs="?", type=Path, help="Vite dist directory or Night Ferry project")
    parser.add_argument("--out", type=Path, help="fresh evidence directory outside the artifact")
    parser.add_argument("--prompts", action="store_true", help="print public tasks without evaluator code")
    args = parser.parse_args()
    if args.prompts and not (args.game or args.artifact or args.out):
        print(PROMPTS.read_text(encoding="utf-8"), end="")
        return 0
    if args.prompts or not all((args.game, args.artifact, args.out)):
        parser.error("use --prompts alone or supply game, artifact and --out")
    try:
        return evaluate(args.game, args.artifact.resolve(), args.out.resolve())
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
