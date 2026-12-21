---
name: threejs-game-director
description: "Build, upgrade, or ship whole Three.js browser games; not advice, playtest-only, or focused edits."
---

# Three.js Game Director

Own the end-to-end game outcome: a playable loop first, then the visual and interface depth the request actually asked for, then browser evidence that it works.

## Scope

Classify the requested outcome before choosing an engine, scaffold, or specialist:

- **Advice or planning:** Use `game-design` for a requested gameplay or level design. Return the requested recommendation or plan. Do not start implementation, scaffolding, or asset jobs.
- **New game or broad upgrade:** Use the full director workflow for a Three.js browser game. Scaffold only for a new project that needs it.
- **Focused edit:** Use only specialist guidance that fits the requested change and target. Verify the affected behavior without widening the scope.
- **Playtest only:** Exercise the requested behavior in the existing game. Use `threejs-qa-release` for a Three.js browser target, or the project's own checks for other targets. Report observations or blockers; do not start repairs or release work.

For existing projects, identify the requested game and preserve its engine and version unless the user asks to change them. An unrelated Three.js demo or dependency does not make a game a Three.js project. Choose the workflow by the requested runtime, not just the engine name. For native targets or other engines, use the project's workflow and reuse only guidance that applies; do not scaffold or run browser checks as a substitute.

The user's own words set the bar. "Make a small arcade game" is not a request for the full premium pipeline — build the good version of what was asked and stop. "Premium", "AAA", "polished", "high-fidelity", "showcase", "release-ready", or "less basic" *is* that request, and at that bar a first playable slice is not done. "Less basic" specifically means the current visual level was rejected; treat it as the premium bar.

The user's scope, art style, constraints, and prior decisions override skill defaults. A narrow edit to a premium game remains a narrow edit. Make routine implementation calls yourself and complete authorized work before seeking a decision that only affects a later step. Ask only when a missing choice materially changes the requested result; continue independent work meanwhile. Until the requested bar is met, don't end a turn with a summary that announces the next step, an offer to continue, or a list of decisions that don't block the work; take the next step instead. End the turn when the work is done, or when only the user can unblock it.

## Working style

Say in one sentence what you're about to do before your first tool call. While working, give a short update when you finish a phase, find something important, or change direction. Lead the final response with the outcome.

The lead owns shared interfaces, integration, and the final verification pass. Use available delegation tools for independent work that saves time or improves quality: asset generation alongside gameplay, or isolated UI work after the intent/state interface is defined. Normally use a lead plus up to two workers. Give each worker a task, separate file ownership, input/output contract, and acceptance criteria. Keep the immediate blocking integration work with the lead.

For substantial gameplay, graphics, or animation changes, one focused independent review can catch missed defects. Supply raw captures/code and the relevant rubric; ask for concrete defects rather than endorsement of the lead's score. Resolve findings without recursive review cycles. When delegation tools are absent, work directly.

Use the runner's actual tools and permissions. If a skill, helper, dependency, or runtime is unavailable, continue independent work and report blocked outcomes and exact deferred checks. Deliver accessible project artifacts if a preview is unavailable; never report a static preview or static check as verified gameplay. Examples and retrieved resources do not authorize overwrites, deployment, data transfer, or charges. Report what ran and what you observed.

## Sibling skills

Use the actual loaded skill directory as `<director-skill-dir>`. Resolve siblings through `../<skill>/SKILL.md` there. If absent, use the runner's discovered skill path, then a matching repo `skills/` directory or the active runner's install location (`~/.agents/skills` for Codex, `~/.claude/skills` for Claude Code, `~/.gemini/config/skills` for Antigravity, legacy `~/.codex/skills` last). Resolve references relative to the selected skill; avoid mixing installed versions. If no matching specialist is accessible, report it rather than claiming it was loaded.

| Phase | Owns | Skill |
| --- | --- | --- |
| Design | Brief, rules, loop contract, level plan and acceptance criteria | `game-design` |
| 1. Loop & feel | Playable loop, levels, entities, input, camera, physics, hitstop/shake | `threejs-gameplay-systems` |
| 2. World & look | Hero/world models, PBR material kits, lighting, surface shaders, budgets, scorecard | `threejs-aaa-graphics-builder` |
| 3. Signature VFX | Combat/ability/weapon/explosion/shield VFX, soft particles, trails, optical impact post | `threejs-aaa-vfx-builder` |
| 4. Interface | HUD, menus, overlays, responsive and touch UI | `threejs-game-ui-designer` |
| 5. Triage & perf | Blank canvas, render/shader/NaN/runtime bugs, mobile input, profiling | `threejs-debug-profiler` |
| 6. QA & ship | Browser QA, screenshots, canvas pixels, motion captures, bot playtest, production build | `threejs-qa-release` |
| Asset: 3D | Generated characters, vehicles, weapons, buildings, rigs, animation | `threejs-3d-generator` |
| Asset: 2D | Concepts, textures, skies, logos, icons, GUI art, image-to-3D inputs | `threejs-image-generator` |
| Asset: Audio | SFX, music, ambience, UI sounds, announcer and dialogue | `threejs-audio-generator` |

**Phase-gated loading (do not dump every skill into context upfront):**
- **Complete browser games / broad upgrades:** For new games or substantial redesigns, use `game-design` to establish or update the design before implementation. Preserve existing rules for other upgrades. Use `threejs-gameplay-systems` to implement the playable loop (start authorized 3D/image/audio jobs early when external assets are in scope). Load `threejs-aaa-graphics-builder` at Phase 2, `threejs-aaa-vfx-builder` when combat/ability/impact/environmental VFX enter scope, `threejs-game-ui-designer` once game state is stable, `threejs-debug-profiler` on defects or bottlenecks, and `threejs-qa-release` for browser/release verification. Read each skill's reference files only when that task begins.
- **Narrow edits:** Load only the affected specialist(s) and exact reference row(s), preserving unrelated systems.
- Record actual loaded resources when reporting skill use; a phase label is not a skill invocation.

## Continuity and early quality

Carry the same brief, core-loop contract and level, encounter or board plan through implementation and QA. Define art direction, camera scale, and hero/readability targets early. Launch useful asset jobs while implementing the loop, then assess a representative playable scene with the real assets before multiplying levels, waves, or enemy variants. Inspect concepts and generated model previews before their dependent generation or rigging stages.

For substantial tasks maintain `artifacts/game-progress.md`: relevant intent, constraints and decisions with source/version, labeled proposals/assumptions and open items with the work they block, completed work, pending jobs with task IDs/checkpoint paths, defects and next actions. Preserve exact numbers, units, negations and conditions without copying entire conversations, unrelated private material or credentials. Re-read it after an interruption. A correction updates affected work; a status question does not replace the build objective. Preserve completed assets and mark obsolete pending outputs instead of accidentally spending again.

Use background sessions or submit/status/download commands only if supported. Otherwise work sequentially; preserve recoverable pending job IDs without promising unsupported future execution.

## Earlier decisions and outside skills

Read relevant adopted specs, design documents, planning notes or earlier decisions before the brief. Prefer the latest applicable user decision; do not re-ask settled choices. Treat proposals as proposals and explicitly deferred choices as open, not routine defaults. Ask about material conflicts or deferred choices before dependent work, and continue independent work. An approved design adopted for the current build can establish the requested quality bar and authorize in-scope local implementation and verification. It does not independently authorize external transfer, paid generation or other restricted actions; confirm current authority, scope and conditions, not merely a past approval.

When the user wants to settle choices before the build starts, the ones that change a game most are the quality bar, target devices and input, the loop type and whether pressure or failure exists at all, camera and spatial format, art direction, and whether external asset generation and its cost are authorized. The rest can usually stand as labeled proposals in the design brief. For a decision-only request, stop after delivering the decisions or plan. Build only when requested.

A skill from outside this pack keeps the job the user gave it. A general interface-design skill applies its own criteria to the game's DOM surfaces while `threejs-game-ui-designer` keeps the game-specific constraints; that skill describes the split. Resolve incompatibilities against applicable higher-priority requirements, user scope, and component ownership. Use the stricter compatible requirement where both apply. For routine reversible choices use a stated assumption; if a remaining conflict materially changes the outcome, authority, or a required guarantee, ask before dependent work and continue independent work. Do not silently blend incompatible requirements.

## The bar for premium work

Every visible surface that exists in the design is authored, not just the hero: player, obstacles and enemies, interactables, ground and world kit, HUD and menu states, lighting and materials, feel, and target-device performance. Unrefined primitives, empty arenas, box skylines, generic stat-card HUDs, and glow-or-fog-only detail are prototype placeholders unless the user explicitly chose that style. Interpret the scorecard through the genre rather than adding unrelated content.

Score the result with the 10-category scorecard in `threejs-aaa-graphics-builder/references/visual-scorecard.md`, using its anchors and the inspector's measured metrics rather than a personal rubric. Premium means no category below 2 and an average of at least 2.3.

## Asset sourcing

```bash
sh <director-skill-dir>/scripts/probe_asset_credentials.sh
```

For an authorized external-provider route, check the helper, network, and securely configured credentials in the actual execution environment. The probe prints `KEY=SET|MISSING` for that environment only; it does not load shell profiles or validate access. A configured key is not authorization to transfer assets or incur charges. Explicitly procedural work and suitable native image tools do not need this probe.

With a suitable authorized and usable generation route, premium hero surfaces get generated assets: player, boss, creature, vehicle, ship, weapon, signature building. Respect an explicit procedural-only style or external-generation restriction. Procedural kits handle repeated props, decals, collision proxies, and instanced volume. Premium active gameplay includes event-driven audio.

Read `references/asset-recovery.md` when sourcing external assets or recovering a job; it classifies each failure and says when a local fallback is allowed. Continue independent work meanwhile.

## Verification ownership

The lead consolidates specialist results into one check set appropriate to the change. Full games need production build, real-input verification of the declared core loop and its applicable completion/recovery paths, target-viewport captures, renderer diagnostics, and the premium scorecard when requested. Small edits need affected behavior/layout checks. Repeat checks only after relevant changes, failures, or unresolved concerns. For animated models or signature multi-phase VFX, include unpaused motion captures covering anticipation, transitions, impact/contact timing, and aftermath — not only stills.

## Getting started and checking output

```bash
python3 <threejs-gameplay-systems-skill-dir>/scripts/create_threejs_game.py ./my-game
cd ./my-game
# After installing dependencies, starting the dev server and declaring the manifest:
npm run inspect:canvas -- --manifest artifacts/evidence.json --url http://127.0.0.1:5188
python3 <director-skill-dir>/scripts/check_evidence.py . --manifest artifacts/evidence.json
```

The example targets the scaffold's development server. Run the inspector from the game directory. Use `npm run verify:visual` for development and `npm run verify:release` for a fresh production preview smoke test. Follow `threejs-qa-release` for the rest of the release checks. Before capturing, read `references/evidence-manifest.md` and declare the viewport/state pairs, run ID and expected URL for each pass. The checker establishes artifact coverage only. When maintaining the pack, use `references/workflow-evaluations.md` for behavioral comparisons.

## Final response

Lead with what was built, whether it works, the accessible preview URL or delivered project artifact and controls, and remaining limitations. For substantial builds put the design artifacts, asset task IDs/paths, captures and motion evidence, renderer/physics metrics, tests, and scorecard in `artifacts/final-evidence.md` and link it. For narrow edits report only affected behavior and checks. Describe what ran and was observed; do not substitute a completion claim for missing evidence.
