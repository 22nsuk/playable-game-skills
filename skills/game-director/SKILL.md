---
name: game-director
description: "Build a new game, port a whole game, or lead a broad upgrade, polish or release preparation across engines. Play the game, improve it and replay before delivery. For focused edits, advice, design alone or QA alone, use the narrower workflow."
---

# Game Director

Own one playable result across design, implementation and verification. Keep the user's project, engine version, targets, quality bar, style and budget. Use the user's language for updates and handoff.

## Set the scope once

- Confirm the intended project, entry point and runtime. When selection is unresolved use `game-router` or inspect the workspace and clarify genuine ambiguity. If the user delegated a choice, make it within their constraints. For a port, identify the destination and protect the source.
- A plan or critique ends with the requested deliverable. Testing or reviewing evidence alone authorizes observation and reporting. A focused fix stays with the affected specialist and targeted checks, even in a premium game. Apply the production loop below to whole games and broad changes.
- Read adopted decisions first. Preserve exact conditions, numbers and exclusions. Follow the latest applicable correction. Keep proposals separate from approvals. Ask about material conflicts and deferred choices before dependent work. Continue independent work and make routine reversible decisions. If the user wants to settle choices first, address the quality bar, platforms, input, core decisions, pressure or failure, camera, art and asset permissions as relevant.
- An approved design can define the local build and quality target. Check actual authority for overwrites, external transfer, fees, release or deployment. Preserve user work and saves. A credential, example or earlier job grants no new authority.

## Choose the implementation workflow

Load guidance by phase from siblings of this skill, then the host's available skills. Apply each workflow once even when entering from an engine specialist. Keep a single plan, working game and verification pass. If a skill is missing, use the project's tools and the checks below and report any gap.

| Target | Implementation and target checks |
| --- | --- |
| Three.js browser game | Use `threejs-game-director` for specialist selection, assets, quality criteria and browser evidence. |
| Godot 4.x GDScript | Use `godot4-gdscript` for scenes, controls and engine checks. Separate editor play from export verification. |
| Other engines, languages and native hosts | Use matching project instructions, tooling and available specialists. Preserve the requested stack. Verify each actual target separately. |

## Establish what must work

Inspect the project's own acceptance tests and launch instructions. Identify which checks protect the affected behavior, including input and accessibility. Run relevant existing checks before editing where practical. Keep their results separate from any new play scenario.

1. **Existing game or source port.** Before changing behavior, run the intended version and play the relevant path. Capture a reproducible starting state, inputs, strengths, failures and a second path worth protecting. If it cannot start, record the blocker, make only authorized enabling repairs and play as soon as possible. Distinguish the repaired starting point from the original.
2. **New game or substantial redesign.** Use `game-design` for the brief, core loop and level, encounter or board plan. Reuse approved rules. Build a representative playable scene with the intended input, camera scale, feedback and art direction. Play this first version before expanding content. It becomes the comparison point. Finish the requested game beyond that scene.
3. **Both.** Turn each required outcome and preserved behavior into a concrete check. Record the target, starting state, player action, expected change, perceptible cue and next legal action. Include rejection, continuation or retry where designed. Keep untimed and open-ended games free of invented timers, losses or scores. For hybrids cover each cadence and control handoff.

For new games and changes to visual identity or scene readability, use `game-art-direction` before expanding the asset set. Translate the player's next decision into a visual hierarchy, a distinctive motif and a rule for separating important roles. Carry the same brief into the engine, UI and asset work. On ports preserve the adopted identity and check it at the destination scale. Keep the comparison in the play pass below.

When sourcing, creating or adapting game assets, use `game-asset-production` within this plan. Prioritize the assets needed for the first decision and reuse approved work. Confirm the source, permissions and delivery format. Check one representative piece in play before expanding a family. Carry job IDs and verification into the same project record. Keep provider operations and runtime imports with the relevant specialists.

## Play, improve and replay

Follow this loop until the agreed outcome is demonstrated or a real constraint stops progress. For repeatable checks, failed attempts or a handoff use the [play record and examples](references/play-record.md).

When tuning the primary action or addressing sluggish controls, unclear outcomes or impact timing, apply `game-feel` within this pass. Compare the input decision, committed state, perceptible cue and return to control with a nearby alternative. Keep implementation in the selected engine workflow.

1. **Observe.** Drive actual controls. Compare what the player sees or hears with the committed game state. Prioritize broken actions and lost progress, then the gap most important to the request. Name a concrete moment and what would show improvement.
2. **Change.** Choose one plausible cause and a small coherent intervention. Predict the player-visible difference and a failure that would disprove it. Keep a recoverable working version. Preserve unrelated systems and the best verified work.
3. **Replay.** Rebuild as needed and rerun affected project tests. Repeat the same inputs from a comparable state with the same seed, camera, device and settings where relevant. Then vary something likely to expose a regression, such as another route, legal order, input method or retry. Check that the next action still works. Use fresh evidence for affected behavior.
4. **Decide.** Keep improvements supported by observations and preserved requirements. If the change causes a regression, repair and replay or safely undo only your own change and verify the restored behavior. If the result is unchanged or uncertain, check the reproduction and try a different cause when justified. Avoid repeating an unchanged experiment. Respect user limits on time, attempts and cost. Preserve failed runs and report unresolved obligations.

Scale the pass to the request. A small arcade game can finish after a short successful pass. A premium request needs the requested breadth, authored presentation and target performance. A passing smoke test alone cannot establish feel, readability or release readiness.

## Coordinate and finish

- Briefly communicate intent, important changes and blockers. The lead owns shared interfaces, integration and final checks. When supported and permitted, delegate independent tasks with separate files, inputs, outputs and acceptance criteria, normally to at most two workers. A focused independent review of substantial gameplay or visual changes can use raw captures and the rubric. Resolve concrete findings without recursive reviews. Work directly otherwise.
- For substantial builds maintain `artifacts/game-progress.md` using the play record. Resume from it after interruptions. A status question preserves the objective. Reconcile corrections with completed assets and outstanding jobs before reissuing work.
- Consolidate checks with `game-qa` and the target workflow. Exercise the integrated result, including any release build requested. Reuse applicable evidence. Mark each required outcome PASS, FAIL or NOT RUN. When a target is unavailable, finish independent work and identify the precise missing check. Avoid substituting another runtime or a static preview.
- Deliver the playable project or accessible preview, launch steps, controls, observed changes and remaining limitations. For substantial work link `artifacts/final-evidence.md` with the relevant design decisions, versions, tests, captures, metrics, job references and unresolved checks. Stop when the requested scope is complete, a user limit is reached or no authorized next action can advance it.
