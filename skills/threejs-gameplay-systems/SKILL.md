---
name: threejs-gameplay-systems
description: "Scaffold Three.js projects and build gameplay loops, input, physics, and cameras; not HUD or art."
---

# Three.js Gameplay Systems

Create or evolve a playable browser game loop with clear ownership, responsive controls, deterministic update order, and a space that shapes player decisions.

Resolve `<this-skill-dir>` and local references from the actual loaded skill file; resolve sibling skills beside it before using runner-discovered alternatives.

## References

| File | Read it when |
| --- | --- |
| `references/game-feel.md` | tuning feel, juice, impact, hitstop, screenshake, player motion preferences, flashes, or claiming polished gameplay |
| `references/genre-design.md` | designing or verifying genre-specific loops, boards, levels, arenas, tracks, waves, holes, puzzles, encounters, or pacing |
| `references/physics-engine-selection.md` | adding or changing physics, collision-heavy gameplay, vehicles, rolling balls, character controllers, sensors, moving platforms |

## Start here

```bash
python3 <this-skill-dir>/scripts/create_threejs_game.py ./my-game
```

Copies `assets/threejs-vite-game/`, rewrites the project name, and gives the game its own visual test and canvas inspector. If the helper cannot run but the assets and file tools are available, copy the scaffold into a new project directory and perform the equivalent setup. `--force` overwrites colliding files in a non-empty directory; use it only with explicit authorization for that overwrite. Deliver a real source project rather than a substitute rendering when the runner cannot preview Three.js.

The scaffold's `tests/input-hud.spec.ts` and fixture cover controls/HUD; `tests/visual.spec.ts` covers real-input, rendering and motion integration. `npm run build` typechecks `tests/`; `npm run verify:visual` runs both specs. Port focused and whole-game assertions to the declared loop and controls, preserving applicable input lifecycle, ownership, activation, feedback, rendering and motion contracts. Follow `threejs-qa-release/references/release-checks.md` for affected checks; do not retain arena-only mechanics just to pass. Omit a case only if its underlying obligation is inapplicable, and record why.

For keyboard/UI routing, follow Access and comfort in `threejs-game-ui-designer/references/ui-patterns.md`. The scaffold centralizes gameplay keys and scroll prevention in `InputController`; custom UI can declare a keyboard scope, and the game's mode controller explicitly blocks and restores gameplay input.

## Design first

For broad game creation or a substantial design change, write three short artifacts or update the existing ones. A narrow mechanic fix uses the existing design and preserves unrelated systems:

**Design brief.** Player promise · target feeling · primary and secondary verbs · decision cadence (seconds, turns, actions, or player-chosen milestones) · what changes across a session · meaningful constraints, trade-offs, or creative affordances · feedback, progression, and recovery where applicable · how the next decision is communicated · non-goals. Identify the loop type and use `references/genre-design.md` to choose its acceptance conditions.

**Core loop contract.** `Player does [verb] toward [goal or intended experience] within [rules/affordances]; [outcome and feedback] inform the next [choice/action]; [progress, ending, and recovery if designed].` Prove each applicable clause through real input: readable affordances, valid action, observable state or authored world change, feedback, and the next meaningful action. For pressure-driven real-time games, prove pressure in the first playable minute, meaningful rewards, and failure/retry. For turn-based, puzzle, or cozy/sandbox loops, prove legal decisions and consequences at their natural cadence; do not invent a timer, score, combat, defeat, or escalation to satisfy the template.

**Level, encounter, or board plan.** Spatial format · camera readability · initial state, first decision and consequence · landmarks/affordances · progression across time, waves, turns, puzzles, or player-selected milestones · challenge and recovery where designed · modular or parameterized content.

"Explore a cool scene" is not a design brief. Require intentional interaction, meaningful choices or creative affordances, feedback, and consequence; pressure is genre-dependent.

Use earlier decisions adopted for the current task as the source for these artifacts; prefer the latest applicable decisions over superseded notes. Fill missing fields with labeled proposals, not claimed user decisions, and carry explicitly deferred choices as open. Map gameplay acceptance criteria to real-input state changes or outcomes; use appropriate separate checks for non-gameplay requirements. If a material conflict or deferred choice would change the loop type, cadence, win/fail structure, or other required outcome, ask before dependent work and continue independent work.

## Build

1. Inspect existing structure, scripts, dependencies, loop, input, camera, entities, state, UI, diagnostics.
2. Keep small ownership boundaries: `core`, `game`, `entities`, `systems`, `assets`, `ui`, `tests`.
3. Implement in playable increments — input, rules/state, applicable entities/collision, feedback, HUD and audio hooks, diagnostics — so something is playable at every step.
   Establish one representative playable encounter, board, or activity at the intended camera scale with actual assets and feedback before expanding content. Enemy, reward, and prop variety should serve the genre's decisions, not a universal asset quota.
4. Tune feel for the primary verb: movement and impact for action games; selection, preview, placement, resolution, and readable transitions for decision-based games. Add physics, timers, or restart systems only when the rules need them.
5. Keep hot paths allocation-light and update order explicit.
6. Route all gameplay randomness through the scaffold's seeded RNG so deterministic test hooks keep working. In discrete-action games, keep authoritative rules independent of rendering and animation; define action acceptance and commit order, and test state transitions without a GPU as well as through real input.

For coordinated work, define input intents, entity/asset interfaces, and events before delegating independent modules. Report changed behavior and local checks to the lead, who owns the consolidated browser pass. When a user changes requirements, update the existing brief and pending tasks instead of restarting completed work.

Gameplay code emits typed gameplay events (e.g. cast, pickup, tile placed, turn resolved, milestone reached); `threejs-aaa-vfx-builder` consumes them for layered 3D/optical VFX and `threejs-audio-generator` produces the synced runtime audio matrix.

## Stack

TypeScript, Vite, Three.js modules, `three/addons/...` for official controls, loaders, and post-processing. `lil-gui` for live-tuned constants. Web Audio for runtime playback. Physics engine choice, timestep, and collider strategy follow `references/physics-engine-selection.md` — Rapier by default when the game needs real simulation.

## What goes wrong

A static demo instead of a playable loop · mechanics bolted onto a scene that was built first · a core loop described but never proven through real input, its consequences, and applicable continuation/recovery paths · a track or arena that decorates rather than shapes decisions · a mechanic that compiles but no input can trigger · camera and controls that lag or hide the next decision · state changes that never reach UI, audio, or VFX · abstractions built before any mechanic needed them.

## Report

Behavior and controls, the three design artifacts for broad builds, applicable loop checks and their actual results, architecture choices and tuned values, changed files, and what you observed during play. Note the physics engine, timestep, and collider strategy when physics is in scope.
