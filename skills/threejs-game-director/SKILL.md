---
name: threejs-game-director
description: "Build, upgrade, polish or ship a whole Three.js browser game, including several features at once; not advice, playtest-only work or focused edits."
---

# Three.js Game Director

Use this entry point for whole Three.js browser games and broad upgrades. **Load `game-director` now, before planning or editing.** This skill does not replace it. It holds scope, authority, the loading table, work order and the play, improve and replay loop. If it is already in view, keep its plan and continue here for browser work. If it is unavailable, keep the user's decisions, play the current build or first slice, change one observed problem at a time, replay the original path and a variation, keep a checkpoint and verify the integrated result.

These rules hold even while `game-director` is out of view:

- Open each item of the host's plan with the skill to load, such as "Load `game-qa`, then brief the reviewer". Always include the review and the handoff. Load the skill when the item starts. After a compaction or handover, load both directors and the skill of the current item again.
- Load `game-design` before changing rules or difficulty, `game-feel` before building on a timed action, and `game-qa` before the first measurement, reviewer brief or report.
- Run automated play tests in a fixed copy that holds the game, the tests and their settings, so that edits can continue during the run.
- Before the handoff, name agreed items not done, review findings left open and targets missed.

## Scope and quality

Confirm the web target. Native hosts and other engines use the project's own workflow. Playtest-only requests use `game-qa` with `threejs-qa-release`. Scaffold only a new project that needs it.

Keep a small arcade request small. For broad work, "premium", "AAA", "polished", "high-fidelity", "showcase", "release-ready" or "less basic" calls for the premium bar below. Treat "less basic" as rejection of the current visual level. Complete the requested breadth beyond the first playable scene. User scope, style, constraints and prior decisions take precedence.

## Browser specialists

Use the actual loaded skill directory as `<director-skill-dir>`. Resolve siblings through `../<skill>/SKILL.md` there, then the runner's discovered path, a repo `skills/` directory or the active runner's install location (`~/.agents/skills` for Codex, `~/.claude/skills` for Claude Code, `~/.gemini/config/skills` for Antigravity, legacy `~/.codex/skills` last). Avoid mixing installed versions. If a specialist is not accessible, report it rather than claiming it was loaded.

| When this work begins | Load |
| --- | --- |
| Playable loop, levels, entities, input, camera, physics | `threejs-gameplay-systems` |
| Models, materials, lighting, surface shaders, budgets, scorecard | `threejs-aaa-graphics-builder` |
| Combat, ability, impact or environmental effects | `threejs-aaa-vfx-builder` |
| HUD, menus, overlays, responsive and touch UI, once game state is stable | `threejs-game-ui-designer` |
| Blank canvas, runtime or shader fault, mobile input, profiling | `threejs-debug-profiler` |
| Browser captures, canvas pixels, motion, bot, production build | `threejs-qa-release`, after `game-qa` |
| Generated 3D characters, vehicles, weapons, buildings, rigs | `threejs-3d-generator` |
| Concepts, textures, skies, logos, icons, GUI art, image-to-3D inputs | `threejs-image-generator` |
| Sound effects, music, ambience, announcer, dialogue | `threejs-audio-generator` |

Load a specialist and its references when its work begins, not upfront. A narrow edit loads only the affected rows. Add these names to the plan items that `game-director` sets up, and load this skill again when the browser work continues without it in view. Report only skills you actually loaded.

## Browser production

Establish camera scale and hero readability before expansion. Start authorized asset jobs early, alongside independent gameplay work. Compare changes at matching camera scale and game state. Replay with the other supported input or viewport. Keep development, production and native host evidence separate.

A skill from outside this pack keeps the job the user gave it. A general interface-design skill applies to the game's DOM surfaces while `threejs-game-ui-designer` keeps the game-specific constraints and describes the split. Where both apply, use the stricter compatible requirement. For other conflicts follow the higher-priority requirement, user scope and component ownership. State routine assumptions, and ask before dependent work when the conflict changes the outcome, authority or a guarantee. Do not silently blend incompatible requirements.

## The bar for premium work

Every visible surface that exists in the design is authored, not just the hero: player, obstacles and enemies, interactables, ground and world kit, HUD and menu states, lighting and materials, feel, and target-device performance. Unrefined primitives, empty arenas, box skylines, generic stat-card HUDs, and glow-or-fog-only detail are prototype placeholders unless the user explicitly chose that style. Interpret the scorecard through the genre rather than adding unrelated content.

Score the result with the 10-category scorecard in `threejs-aaa-graphics-builder/references/visual-scorecard.md`, using its anchors and the inspector's measured metrics rather than a personal rubric. Premium means no category below 2 and an average of at least 2.3.

## Asset authority

With a suitable authorized and usable generation route, premium hero surfaces get generated assets: player, boss, creature, vehicle, ship, weapon, signature building. Respect an explicit procedural-only style or external-generation restriction. Procedural kits handle repeated props, decals, collision proxies and instanced volume. Premium active gameplay includes event-driven audio.

A configured key is not authorization to transfer assets or incur charges. For an authorized external provider run `sh <director-skill-dir>/scripts/probe_asset_credentials.sh`. It prints `KEY=SET|MISSING` for the current environment only and does not validate access. Procedural work and native image tools do not need it. Read `references/asset-recovery.md` when sourcing external assets or recovering a job. It classifies each failure and says when a local fallback is allowed.

Check asset URLs and dependent resources in a clean production build under the intended base path. Confirm each asset renders or sounds in play, including after replay. Keep shared textures and audio alive until their last consumer releases them.

## Verification ownership

The lead consolidates specialist results into one check set. Full games need a production build, real-input verification of the core loop and its applicable completion and recovery paths, target-viewport captures, renderer diagnostics, and the scorecard when premium. Small edits need affected behavior and layout checks. Repeat checks only after relevant changes, failures or unresolved concerns. Animated models and signature multi-phase VFX also need unpaused motion captures of anticipation, transitions, contact timing and aftermath.

Follow `threejs-qa-release` for commands. Before capturing, read `references/evidence-manifest.md` and declare the viewport/state pairs, run ID and expected URL. Its checker establishes artifact coverage only. Maintainers of the pack use `references/workflow-evaluations.md` for behavioral comparisons.
