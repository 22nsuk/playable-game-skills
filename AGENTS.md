# Agent Instructions

For game tasks where the engine, target project, runtime or scope needs selection, start from `skills/game-router/SKILL.md`. Keep the requested project and engine version. Use the project's own workflow for native targets and other engines. The default stack and browser evidence below apply to Three.js web games.

For whole-game builds, ports and broad upgrades, use `skills/game-director/SKILL.md` across engines with the relevant target workflow. Play existing games before editing when possible. For new games establish a playable comparison scene. Improve one observed problem at a time and replay the original path and a meaningful variation. Keep one shared plan and verification pass.

For gameplay design or critique, use `skills/game-design/SKILL.md` across engines. Load it before changing difficulty, balance or progression, and for tutorials and story. Aim content behind a gate at the players who passed the gate. A design-only request ends with the requested plan or critique. New builds and substantial redesigns carry the same loop contract into implementation and QA.

Use `skills/game-art-direction/SKILL.md` for game visual identity, art briefs, creative screenshot critique and distinguishing roles at play size. A brief or critique alone ends with that deliverable. For implementation, carry the visual decisions into the chosen engine and compare the same playable moment plus a difficult variation in the existing verification pass.

Use `skills/game-asset-production/SKILL.md` for asset inventories, sourcing, production, import and replacement. Respect plan-only and file-only scope. Carry the same source, permission, cost and recovery record into the target workflow. Inspect one representative asset in play before expanding the set.

Use `skills/game-feel/SKILL.md` before adding or retiming a player action, and for control response, movement weight, action timing and readable feedback across engines. Pair it with the project's implementation workflow. Compare an accepted action with a rejection, interruption or variation and the next action. Keep tests and evidence in the existing play pass.

For confirmed Godot 4.x GDScript work, use `skills/godot4-gdscript/SKILL.md`. Preserve the project's version, active scene and scripting language. Keep Godot 3, C# and migration tasks on their own project workflows. Use the optional puzzle, real-time 2D or 3D examples only in a new destination. Godot AI MCP is optional. Match the editor to the requested project before using it. Keep headless rules, rendered input and exported build evidence separate.

For broad requests to build, upgrade, polish, or finish a Three.js browser game, add `skills/threejs-game-director/SKILL.md` for browser specialists and production checks. It also remains a direct entry point. A focused request can go directly to the relevant specialist.

The same skill pack serves Codex, Claude Code, and Antigravity. Keep skills in `skills/<name>/` with matching frontmatter and `agents/openai.yaml`. Installation and validation discover skills independently of engine and prefix. The user's requested scope, art style, constraints, and prior decisions take precedence over skill defaults. Use the runner's available tools.

## Coordination

- The lead owns scope, shared interfaces, integration, and one consolidated verification pass. Delegate independent work when it improves quality or saves time, normally to at most two workers with separate file ownership and explicit outputs. One focused independent review is useful for substantial gameplay, graphics, VFX, or animation changes. Start a review of rules, saved data and measuring tools once they are settled, without waiting for a long run. Continue directly when delegation tools are unavailable.
- Load specialist skills and their references phase-by-phase as each phase begins rather than dumping every reference upfront; narrow changes load only affected skills and references. Follow the loading table in `skills/game-director/SKILL.md`. Open each remaining item of the host's plan or todo list with the skill to load, such as "Load `game-qa`, then brief the reviewer", and include the review and the handoff, because that list survives when skill text is dropped. Reload the director and the current specialist after the context is compacted or handed over.
- For substantial builds, keep `artifacts/game-progress.md` current with intent, constraints, completed work, pending task IDs/checkpoints, defects, and next actions. Apply user corrections to pending work and preserve completed assets.

## Default Technical Stack

- TypeScript, Vite, npm package imports, Three.js modules; `three/addons/...` for official controls, loaders, and post-processing helpers.
- Physics: custom collision for arcade triggers, Rapier as the default robust engine, `cannon-es` as a lightweight JS fallback. See `skills/threejs-gameplay-systems/references/physics-engine-selection.md` when physics is in scope.
- `lil-gui` for local tuning; a lightweight HUD or `stats.js` for frame diagnostics when performance matters.
- WebGPU is conditional: `WebGPURenderer` only when the project benefits, with a WebGL/WebGL2 fallback.

## Quality Bar

For Three.js browser games the full bar lives in `skills/threejs-game-director/SKILL.md`. In short:

- A playable loop comes first — a static scene is not done. Broad game creation starts from a design brief, core loop contract, and level, encounter, or board plan. Verify the genre's actual decision cadence and applicable outcomes; do not invent timers, scores, or loss for untimed or open-ended play.
- The user's own words set the scope. A small arcade game is not a request for the premium pipeline; "premium", "AAA", "polished", "release-ready", or "less basic" is, and at that bar a first playable slice is not finished.
- Premium claims use the 10-category scorecard in `skills/threejs-aaa-graphics-builder/references/visual-scorecard.md` with its anchors and the inspector's measured metrics: no category below 2, average at least 2.3.
- With an authorized, usable generation route, premium hero surfaces get generated assets unless the user chose procedural art or restricted external generation. For provider APIs, `skills/threejs-game-director/scripts/probe_asset_credentials.sh` reports credential presence in the active environment only; a configured key is not authorization for transfer or charges. Classify failures and recover accepted tasks before falling back; follow `skills/threejs-game-director/references/asset-recovery.md`.
- Establish the art direction, camera scale, and representative playable scene before expanding content. Asset counts come from the genre and design brief.
- Generic stat-card HUDs, cube obstacles, and skyline boxes are prototype placeholders unless the user asked for that style.
- Resize, and mobile input when mobile is a target, belong in the first implementation path, not a final afterthought.

## Evidence

For all engines use `skills/game-qa/SKILL.md` to verify the requested behavior on each actual target. Load it before measuring, reporting that something works or briefing a reviewer. Exercise real input and applicable transitions, continuation and recovery. Check both ends of the supported screen sizes. After changing saved data or settings, run the save and progression tests right then. Record failures and unavailable checks separately. Headless rule tests cannot establish rendered play. Keep web, desktop, simulator and device results distinct. The optional structured plan and checker are documented in `skills/game-qa/references/runtime-evidence.md`. Small edits receive targeted verification. Reuse valid evidence without repeating unchanged suites.

For complete Three.js web games, add `skills/threejs-qa-release/SKILL.md`. Capture active-play screenshots for the target viewports plus canvas-pixel evidence with the scaffold's `npm run inspect:canvas` and `npm run verify:visual`, or `skills/threejs-qa-release/scripts/inspect-threejs-canvas.mjs`. Animated work also needs motion evidence.

`skills/threejs-game-director/scripts/check_evidence.py <project> --manifest <manifest.json>` verifies the declared viewport/state captures from the current run. The format lives in `skills/threejs-game-director/references/evidence-manifest.md`. Legacy `--report` checks file existence but cannot prove current-run coverage or visual quality.
