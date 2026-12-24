---
name: game-router
description: "Choose the project, engine and workflow when a game task leaves them open; not when they are already named, nor for ordinary sites or viewers. Use for mixed repositories, unclear targets or scope, engine comparisons and games with several targets. A direct specialist request can skip it."
---

# Game Router

Choose the smallest workflow that delivers the requested outcome. Carry it out unless the user asked only for a route. Reconsider the decision when the user changes the target or scope.

## Classify the request

- **none** — For a non-game task, continue with ordinary tools or the relevant non-game skill. A WebGL viewer, a scoreboard website or a game-themed illustration alone does not establish a game task.
- **advice** — Answer engine comparisons, technical planning and explanations directly. Leave files, installations and asset jobs alone.
- **design** — For a gameplay design or critique as the deliverable, use `game-design` for rules, balance, loops, progression, levels or encounters. Stop with the requested design. If implementation is also requested, classify by the build, upgrade or edit instead.
- **art** — A visual brief, style guide or creative critique of game frames as the deliverable uses `game-art-direction`. This includes proposals for distinguishing roles in play. General explanations stay on advice. Requests to run tests or verify existing criteria stay on QA. For implementation, classify by the build, upgrade or edit.
- **assets** — Use `game-asset-production` for an asset inventory, sourcing plan, credits handoff or game asset files independent of an engine. A plan stops before production. For production targeting a particular game runtime, including a generator chain, use **edit**. Use **build** or **upgrade** for whole games.
- **playtest** — Exercise the requested behavior with real input in the existing game and report observations or blockers. **verify** covers build, release, evidence review and non-interactive checks such as headless rule tests. Neither authorizes repairs, scaffolding or deployment.
- **edit** — Keep focused changes narrow, even in a premium project. Include relevant checks. A request to reproduce and fix a bug includes the fix.
- **build** or **upgrade** — Classify by the destination project. Creating a game or a separate port is a build, even with an existing source game. Broad changes to an existing target, including several features or systems requested together, in-place migration and preparing the whole game to ship, are upgrades. Keep the requested quality bar and prior decisions.

## Identify the target before choosing tools

1. Follow the requested game, path, version and platform. Inspect its own launch instructions, manifest and active entry point. Preserve the existing engine and version unless migration is requested. In a port, distinguish source from destination. A nearby demo, transitive dependency or exported build alone is weak evidence.
2. Look locally for evidence such as a Godot project.godot and scene, Unity ProjectSettings/ProjectVersion.txt and Assets, an Unreal .uproject, or a package.json with an active Three.js, Phaser or other game entry. Check the actual renderer and build target. Web export alone does not imply Three.js.
3. If the requested project is ambiguous, choose **resolve** before calling the CLI or loading any specialist. Two games can share both engine and runtime. Use the path, current context and local evidence to identify the intended game. If several still fit, ask which one to use. Resume routing once identified.
4. For a new game, choose a suitable stack within the user's constraints when delegated, then route again. Continue work independent of unresolved choices.
5. Route explicitly requested targets independently. Expo Web and a WebView's browser content can use web checks. The native shell and native builds require their own simulator or device evidence. Keep untested targets explicit.

## Choose a workflow

For **none** and **advice** stop routing after classification. Use the **design** route with `game-design` for rules and the **art** route with `game-art-direction` for visual direction. Standalone **assets** uses `game-asset-production`. These routes need no engine choice. For combined plans start with rules if requested, then visual direction, then the asset list. Resolve ambiguous projects first when the deliverable depends on choosing one.

For **playtest** and **verify**, choose the **qa** route. List `game-qa` first for all engines. Append `threejs-qa-release` for a confirmed Three.js web game or `godot4-gdscript` for a confirmed Godot 4 GDScript game. Use the project's own checks on other targets. For an unresolved choice between the Three.js browser and project workflows, **resolve** first.

For **Godot**, inspect the target scene's attached scripts, engine version and project instructions. Real-time 2D and 3D use the same routing criteria. Godot AI MCP is an optional tool, and an active editor alone cannot select a project or establish its language. Use the **godot** route only for Godot 4.x GDScript work, including web exports. For a new Godot 4 game or separate port, default to GDScript when the language choice is open. For existing games require evidence of both version and language. A project.godot file alone is insufficient. Keep Godot 3, C#, unknown versions or languages, and in-place major migrations on **project** unless the specific task is confirmed to fit the Godot 4 GDScript workflow.

For **build** and **upgrade**, start with `game-director` and add the matching implementation skill from the table. Keep the route name for the target workflow. List only these entry skills in the routing decision. The director brings in design, art direction, asset production and response tuning when needed, then QA at verification time. A directly requested, applicable specialist can be used without a routing round trip.

| Target | Route | Build or upgrade, in order | Focused edit |
| --- | --- | --- | --- |
| Three.js browser game | director | `game-director`, `threejs-game-director` | **focused** with the specialists below in task order, or **project** for other edits |
| Godot 4.x GDScript | godot | `game-director`, `godot4-gdscript` | **godot** with `godot4-gdscript` |
| Other engines, native hosts and remaining targets | project | `game-director` | **project** with the project's own tools |

For **edit**, keep the director out of focused changes. Assemble the skill list in this order, once per skill.

1. **design** — Add `game-design` when the edit retunes difficulty, balance, economy or progression, or needs a tutorial or story designed. Setting one value the user already chose skips it.
2. **art** — Add `game-art-direction` to define or unify a visual identity, or to distinguish roles by silhouette, palette and visual hierarchy in a scene. Making an individual asset, setting a material value or adjusting HUD layout alone does not require art direction.
3. **assets** — Add `game-asset-production` for sourcing, making, adapting, importing or replacing game assets. For Three.js web add the appropriate specialists below, including image, model or audio for generation. Changing only playback code, settings, effects, layout or styling of existing elements skips production.
4. **feel** — Add `game-feel` when adding an action whose timing matters, changing its speed or tuning how play responds or communicates. Examples include a new parry, jump buffering, sluggish steering, hit weight, unclear rejection and preserving impact cues with reduced motion. A specific height, collision fix, new binding or effect alone stays with its implementation specialist.
5. Add the engine skills from the table. For Three.js web, use the **focused** route with explicitly targeted specialists in task order. Only when none is specified, default design to gameplay, art and assets to graphics, then feel to gameplay, listing each once. For **project**, add no engine skill.
6. **qa** — Only for explicitly requested checks alongside the change, append `game-qa` and, for Three.js web, `threejs-qa-release`. A playtest without edits stays on the QA route.

Preserve source loops on ports. Never substitute a Three.js scaffold or browser run for missing target support.

### Three.js web edit specialists

| Focus | Skill |
| --- | --- |
| gameplay, physics, input or camera | `threejs-gameplay-systems` |
| graphics, materials or lighting | `threejs-aaa-graphics-builder` |
| vfx, combat or impact effects | `threejs-aaa-vfx-builder` |
| ui, HUD or menus | `threejs-game-ui-designer` |
| debug, runtime faults or profiling | `threejs-debug-profiler` |
| model generation or rigging | `threejs-3d-generator` |
| image generation or editing | `threejs-image-generator` |
| audio generation or integration | `threejs-audio-generator` |
| qa explicitly requested alongside an edit | `game-qa`, then `threejs-qa-release` |

Use **project** for edits outside these specialties. Resolve each chosen sibling relative to this skill's directory, then through the host's available skills. If unavailable, say so and continue applicable project work. A route grants no additional authority for paid generation, uploads, publishing or overwrites.

For a reproducible decision after interpreting the request, run the bundled helper from this skill directory. It reads normalized facts, prints a recommendation and makes no project changes. Use the tables directly when Python is unavailable.

```sh
python3 scripts/route.py --intent art
python3 scripts/route.py --intent assets
python3 scripts/route.py --intent edit --engine threejs --runtime web --focus assets image model
python3 scripts/route.py --intent edit --engine threejs --runtime web --focus design
python3 scripts/route.py --intent edit --engine threejs --runtime web --focus art graphics ui
python3 scripts/route.py --intent edit --engine threejs --runtime web --focus ui qa
python3 scripts/route.py --intent edit --engine godot4-gdscript --runtime native --focus feel qa
python3 scripts/route.py --intent build --engine godot4-gdscript --runtime native
```

Use one identified project per call for project-specific work. For a standalone deliverable use `--intent design`, `--intent art` or `--intent assets`. Pass threejs for Three.js, godot4-gdscript for the supported Godot workflow, godot for other Godot targets, or the actual engine name. Pass runtime web, native (including desktop, simulator and device) or headless (engine logic without a rendered player). For edits use design, art, assets, feel, the applicable Three.js focus keys below the workflow table and qa as needed. Omit unknown engine or runtime facts for that project. Read `<this-skill-dir>/scripts/route.py` or run it with --help for accepted inputs.
