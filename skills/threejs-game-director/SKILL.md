---
name: threejs-game-director
description: "Build, upgrade, or ship whole Three.js browser games; not advice, playtest-only, or focused edits."
---

# Three.js Game Director

Use this entry point for whole Three.js browser games and broad upgrades. Apply `game-director` once for scope, earlier decisions, coordination, continuity and the play, improve and replay cycle. If already active, keep its plan and continue here for the browser work. If unavailable, preserve the user's decisions, play the existing build or first slice, change one observed problem at a time and replay both the original path and a variation. Keep a checkpoint and verify the integrated result.

## Scope and quality

Confirm the requested project, engine version and web target. Use the project's own workflow for native hosts and other engines. Keep advice and design requests to their deliverables. Focused edits use the relevant specialists and targeted checks. Playtest-only requests use `game-qa` with `threejs-qa-release` and end with observations or blockers. Scaffold only a new project that needs it.

Keep a small arcade request small. For broad work, "premium", "AAA", "polished", "high-fidelity", "showcase", "release-ready" or "less basic" calls for the premium bar below. Treat "less basic" as rejection of the current visual level. Complete the requested breadth beyond the first playable scene. User scope, style, constraints and prior decisions take precedence.

## Sibling skills

Use the actual loaded skill directory as `<director-skill-dir>`. Resolve siblings through `../<skill>/SKILL.md` there. If absent, use the runner's discovered skill path, then a matching repo `skills/` directory or the active runner's install location (`~/.agents/skills` for Codex, `~/.claude/skills` for Claude Code, `~/.gemini/config/skills` for Antigravity, legacy `~/.codex/skills` last). Resolve references relative to the selected skill; avoid mixing installed versions. If no matching specialist is accessible, report it rather than claiming it was loaded.

| Phase | Owns | Skill |
| --- | --- | --- |
| Design | Brief, rules, loop contract, level plan and acceptance criteria | `game-design` |
| Art direction | Identity, silhouettes, visual hierarchy and a representative gameplay view | `game-art-direction` |
| 1. Loop & feel | Playable loop, levels, entities, input, camera, physics and feedback | `threejs-gameplay-systems` with `game-feel` for response tuning |
| 2. World & look | Hero/world models, PBR material kits, lighting, surface shaders, budgets, scorecard | `threejs-aaa-graphics-builder` |
| 3. Signature VFX | Combat/ability/weapon/explosion/shield VFX, soft particles, trails, optical impact post | `threejs-aaa-vfx-builder` |
| 4. Interface | HUD, menus, overlays, responsive and touch UI | `threejs-game-ui-designer` |
| 5. Triage & perf | Blank canvas, render/shader/NaN/runtime bugs, mobile input, profiling | `threejs-debug-profiler` |
| 6. QA & ship | Loop checks and target verdicts, then browser captures, canvas pixels, motion, bot and production checks | `game-qa` and `threejs-qa-release` |
| Asset production | Source, reuse, delivery requirements and integration checks across media | `game-asset-production` |
| Asset: 3D | Generated characters, vehicles, weapons, buildings, rigs, animation | `threejs-3d-generator` |
| Asset: 2D | Concepts, textures, skies, logos, icons, GUI art, image-to-3D inputs | `threejs-image-generator` |
| Asset: Audio | SFX, music, ambience, UI sounds, announcer and dialogue | `threejs-audio-generator` |

**Phase-gated loading (do not dump every skill into context upfront):**
- **Complete browser games / broad upgrades:** For new games or substantial redesigns, use `game-design` to establish or update the design before implementation. Load it too when an upgrade changes rules or difficulty, or adds a tutorial or story. Preserve all other existing rules. Use `threejs-gameplay-systems` to implement the playable loop (start authorized 3D/image/audio jobs early when external assets are in scope). Load `threejs-aaa-graphics-builder` at Phase 2, `threejs-aaa-vfx-builder` when combat/ability/impact/environmental VFX enter scope, `threejs-game-ui-designer` once game state is stable, `threejs-debug-profiler` on defects or bottlenecks, and `game-qa` with `threejs-qa-release` for the combined verification pass. Read each skill's reference files only when that task begins.
- **Narrow edits:** Load only the affected specialist(s) and exact reference row(s), preserving unrelated systems.
- Record actual loaded resources when reporting skill use; a phase label is not a skill invocation.
- **Long sessions:** after the context is compacted, summarized or handed over, reload this skill, `game-director` and the current phase's specialist before continuing.

## Browser production

For a new look or a visual hierarchy problem, use `game-art-direction` once. Reuse the shared visual brief if already present. Establish camera scale and hero readability before expansion. Launch authorized asset jobs alongside independent gameplay work. Inspect concepts and generated model previews before dependent generation or rigging. Play a representative scene with real assets before multiplying levels, waves or enemy variants. Track job IDs and recovery paths in `artifacts/game-progress.md` for substantial work. Preserve completed assets and reconcile superseded requests before spending again.

Compare changes at matching camera scale and game state. Replay with the other supported input or viewport and check the layout during play. Keep development, production and any native host evidence separate.

A skill from outside this pack keeps the job the user gave it. A general interface-design skill applies its own criteria to the game's DOM surfaces while `threejs-game-ui-designer` keeps the game-specific constraints; that skill describes the split. Resolve incompatibilities against applicable higher-priority requirements, user scope, and component ownership. Use the stricter compatible requirement where both apply. For routine reversible choices use a stated assumption; if a remaining conflict materially changes the outcome, authority, or a required guarantee, ask before dependent work and continue independent work. Do not silently blend incompatible requirements.

## The bar for premium work

Every visible surface that exists in the design is authored, not just the hero: player, obstacles and enemies, interactables, ground and world kit, HUD and menu states, lighting and materials, feel, and target-device performance. Unrefined primitives, empty arenas, box skylines, generic stat-card HUDs, and glow-or-fog-only detail are prototype placeholders unless the user explicitly chose that style. Interpret the scorecard through the genre rather than adding unrelated content.

Score the result with the 10-category scorecard in `threejs-aaa-graphics-builder/references/visual-scorecard.md`, using its anchors and the inspector's measured metrics rather than a personal rubric. Premium means no category below 2 and an average of at least 2.3.

## Asset sourcing

Apply `game-asset-production` once when producing or replacing assets. Reuse its record and the approved brief. Keep the browser quality bar and provider recovery below. Check URLs and dependent resources in a clean production build under the intended base path. Confirm the asset renders or sounds in play, including after replay. Keep shared textures and audio alive until their last consumer releases them.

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
