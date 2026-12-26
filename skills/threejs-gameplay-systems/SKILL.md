---
name: threejs-gameplay-systems
description: "Scaffold a Three.js game or code its mechanics: loop, input, movement, camera, physics, enemies, levels, progression, retry; not HUD, art or effects."
---

# Three.js Gameplay Systems

Create or evolve a playable browser game loop with clear ownership, responsive controls, deterministic update order, and a space that shapes player decisions.

Resolve `<this-skill-dir>` and local references from the actual loaded skill file; resolve sibling skills beside it before using runner-discovered alternatives.

## References

| File | Read it when |
| --- | --- |
| `references/game-feel.md` | tuning feel, juice, impact, hitstop, screenshake, player motion preferences, flashes, or claiming polished gameplay |
| `game-design/references/genre-design.md` | designing or verifying genre-specific loops, boards, levels, arenas, tracks, waves, holes, puzzles, encounters, or pacing |
| `references/portable-rules.md` | replacing the scaffold's sample rules, choosing a time step, recording a run, or moving a game to or from another engine or a server |
| `references/physics-engine-selection.md` | adding or changing physics, collision-heavy gameplay, vehicles, rolling balls, character controllers, sensors, moving platforms |

## Before implementation

For a new game or substantial rules change, use `game-design` for the brief, core loop contract and level, encounter or board plan. Reuse the director's agreed design when available. For a narrow fix, preserve unrelated rules and work from the affected behavior. If the design skill is unavailable, identify the player action, consequence, feedback, next decision and applicable recovery from the project before implementing.

## Scaffold a new project

Use the scaffold only for a new Three.js browser project that needs it. For an existing game, continue with its own structure and toolchain.

```bash
python3 <this-skill-dir>/scripts/create_threejs_game.py ./my-game
```

Copies `assets/threejs-vite-game/`, rewrites the project name, and gives the game its own visual test and canvas inspector. If the helper cannot run but the assets and file tools are available, copy the scaffold into a new project directory and perform the equivalent setup. Choose a destination outside the scaffold itself. `--force` overwrites colliding files in a non-empty directory; use it only with explicit authorization for that overwrite. Deliver a real source project rather than a substitute rendering when the runner cannot preview Three.js.

The scaffold keeps its rules in `src/rules/`, its numbers in `src/data/` and its drawing in `src/view/`. `src/game/Game.ts` connects them in fixed steps. `npm run test:rules` checks the rules and a recorded run without a browser. `tests/input-hud.spec.ts` covers controls and HUD, `tests/visual.spec.ts` real input, rendering and motion, and `tests/game.spec.ts` facing, sound, lost graphics, cleanup and display sizes. `npm run build` typechecks `tests/`; `npm run verify:visual` runs all three specs. Start other browser tests with `npm test -- <test files and Playwright options>`. The scaffold's `run-tests.mjs` copies the project and runs the game, its settings and the tests in that copy, so edits made during the run apply to the next one. The copy is a new folder in `.test-runs/`, named at the end, and stays there as it was tested, with its build, results and new screenshot baselines. With the scaffold's settings, nothing else in the project is written to. Playwright names each new baseline. Check it there, then copy the ones you accept to the same place in the project. Keep every output folder inside the project folder. A run stops if Vite's `build.outDir` leads out of its folder in `.test-runs/`, or Playwright's `--output` out of the copy. Other output settings are not checked and can overwrite files if they climb out. The copy leaves out `artifacts/`, `dist/` and earlier results, shares `node_modules` and reads `.env` files from the project when the build or server starts. If the game or its tests need one of those folders or files from outside the project, include them in the copy. A Vite setting that reads `.env` files itself needs the project folder from `GAME_TEST_PROJECT`. Port focused and whole-game assertions to the declared loop and controls, preserving applicable input lifecycle, ownership, activation, feedback, rendering and motion contracts. Follow `threejs-qa-release/references/release-checks.md` for affected checks; do not retain arena-only mechanics just to pass. Omit a case only if its underlying obligation is inapplicable, and record why.

For keyboard/UI routing, follow Access and comfort in `threejs-game-ui-designer/references/ui-patterns.md`. The scaffold centralizes gameplay keys and scroll prevention in `InputController`; custom UI can declare a keyboard scope, and the game's mode controller explicitly blocks and restores gameplay input.

## Build

1. Inspect existing structure, scripts, dependencies, loop, input, camera, entities, state, UI, diagnostics.
2. Keep small ownership boundaries: `rules`, `data`, `game`, `core`, `view`, `systems`, `tests`. Rules decide, the view only draws. Follow the structure of an existing game instead when it has one.
3. Implement in playable increments — input, rules/state, applicable entities/collision, feedback, HUD and audio hooks, diagnostics — so something is playable at every step.
   Establish one representative playable encounter, board, or activity at the intended camera scale with actual assets and feedback before expanding content. Enemy, reward, and prop variety should serve the genre's decisions, not a universal asset quota.
4. For response tuning use `game-feel` with the local Three.js reference. Compare input, state, visible feedback and the next action for movement or impact, selection or placement. Try a miss, rejection or cancellation. Add physics, timers or restart systems only when the rules need them.
5. Keep hot paths allocation-light and update order explicit.
6. Use seeded randomness everywhere so deterministic test hooks keep working. Keep the generator state in the run when it affects the outcome. The scaffold's own generator is for presentation. In discrete-action games, keep authoritative rules independent of rendering and animation; define action acceptance and commit order, and test state transitions without a GPU as well as through real input.

For coordinated work, define input intents, entity/asset interfaces, and events before delegating independent modules. Report changed behavior and local checks to the lead, who owns the consolidated browser pass. When a user changes requirements, update the existing brief and pending tasks instead of restarting completed work.

Gameplay code emits typed gameplay events (e.g. cast, pickup, tile placed, turn resolved, milestone reached); `threejs-aaa-vfx-builder` consumes them for layered 3D/optical VFX and `threejs-audio-generator` produces the synced runtime audio matrix.

## Stack

TypeScript, Vite, Three.js modules, `three/addons/...` for official controls, loaders, and post-processing. `lil-gui` for live-tuned constants. Web Audio for runtime playback. Physics engine choice, timestep, and collider strategy follow `references/physics-engine-selection.md` — Rapier by default when the game needs real simulation.

## What goes wrong

A static demo instead of a playable loop · mechanics bolted onto a scene that was built first · a core loop described but never proven through real input, its consequences, and applicable continuation/recovery paths · a track or arena that decorates rather than shapes decisions · a mechanic that compiles but no input can trigger · camera and controls that lag or hide the next decision · state changes that never reach UI, audio, or VFX · abstractions built before any mechanic needed them.

## Report

Behavior and controls, the three design artifacts for broad builds, applicable loop checks and their actual results, architecture choices and tuned values, changed files, and what you observed during play. Note the physics engine, timestep, and collider strategy when physics is in scope.
