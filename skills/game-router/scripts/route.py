#!/usr/bin/env python3
"""Recommend a workflow without inspecting the workspace. Resolve ambiguous project
selection first. Standalone deliverables need no engine or runtime."""

import argparse
import json


STANDALONE = {"design": "game-design", "art": "game-art-direction", "assets": "game-asset-production"}
SHARED_SPECIALISTS = {"art": STANDALONE["art"], "assets": STANDALONE["assets"], "feel": "game-feel"}
WEB_DEFAULTS = {"art": "graphics", "assets": "graphics", "feel": "gameplay"}
WEB_SPECIALISTS = {
    "gameplay": "threejs-gameplay-systems",
    "graphics": "threejs-aaa-graphics-builder",
    "vfx": "threejs-aaa-vfx-builder",
    "ui": "threejs-game-ui-designer",
    "debug": "threejs-debug-profiler",
    "model": "threejs-3d-generator",
    "image": "threejs-image-generator",
    "audio": "threejs-audio-generator",
}


def recommend(intent, engine, runtime, focus):
    if intent in ("none", "advice"):
        return intent, []
    if intent in STANDALONE:
        return intent, [STANDALONE[intent]]
    project = runtime in ("native", "headless") or engine not in ("unknown", "threejs", "three.js")
    if not project and (engine == "unknown" or runtime == "unknown"):
        return "resolve", []
    godot = engine == "godot4-gdscript"
    qa = ["game-qa"]
    if godot:
        qa.append("godot4-gdscript")
    elif not project:
        qa.append("threejs-qa-release")
    if intent in ("playtest", "verify"):
        return "qa", qa
    if intent in ("build", "upgrade"):
        if godot:
            return "godot", ["game-director", "godot4-gdscript"]
        if project:
            return "project", ["game-director"]
        return "director", ["game-director", "threejs-game-director"]
    shared = [key for key in SHARED_SPECIALISTS if key in focus]
    skills = [SHARED_SPECIALISTS[key] for key in shared]
    route = "project"
    if godot:
        route = "godot"
        skills.append("godot4-gdscript")
    elif not project and focus:
        route = "focused"
        web = [key for key in focus if key in WEB_SPECIALISTS]
        if not web:
            web = [WEB_DEFAULTS[key] for key in shared]
        skills.extend(WEB_SPECIALISTS[key] for key in dict.fromkeys(web))
    if "qa" in focus:
        skills.extend(skill for skill in qa if skill not in skills)
    return route, skills


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intent", required=True,
                        choices=("none", "advice", *STANDALONE, "build", "upgrade", "edit", "playtest", "verify"))
    parser.add_argument("--engine", default="unknown", type=lambda value: value.strip().lower() or "unknown",
                        help="Use threejs for Three.js, godot4-gdscript for a confirmed Godot 4 GDScript "
                             "target, godot for other Godot projects, or the project's engine name.")
    parser.add_argument("--runtime", default="unknown", choices=("web", "native", "headless", "unknown"))
    parser.add_argument("--focus", nargs="+", choices=[*SHARED_SPECIALISTS, *WEB_SPECIALISTS, "qa"], default=[],
                        help="Specialties for a focused edit in task order.")
    args = parser.parse_args()
    if args.focus and args.intent != "edit":
        parser.error("--focus applies only to edit")
    route, skills = recommend(args.intent, args.engine, args.runtime, args.focus)
    print(json.dumps({"intent": args.intent, "route": route, "skills": skills}))


if __name__ == "__main__":
    main()
