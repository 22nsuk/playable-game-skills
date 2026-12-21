---
name: threejs-qa-release
description: "Playtest and verify Three.js browser games and web builds; not native QA or bug triage."
---

# Three.js QA Release

Verify the game as a player will encounter it. For playtest-only requests, use the existing game and report what you observed or could not run; do not fix it or prepare a release unless requested.

## Target scope

Use these checks for the requested Three.js web target, including Expo Web when applicable. For a WebView, browser evidence covers only the web game inside it, not the native host's lifecycle, device integration, or release. For an Expo/React Native native target, use the project's own device or simulator checks; do not substitute a web run. Mark inaccessible target checks NOT RUN.

Resolve `<this-skill-dir>` and local references from the actual loaded skill file; resolve sibling skills beside it before using runner-discovered alternatives. Run the inspector from the game project with its npm dependencies installed, when the host exposes a compatible Node.js, browser, and accessible server. If a runner preview permits real interaction, use it for the checks it supports and identify any missing diagnostic or device coverage. If no compatible browser is accessible, deliver exact deferred commands and mark runtime checks NOT RUN; do not infer them from static analysis.

## References

| File | Read it when |
| --- | --- |
| `references/release-checks.md` | mobile verification, access and comfort, UI/input or motion changes, production release, performance evidence, or release-failure traps |
| `references/visual-test-harness.md` | screenshot baselines, visual regression, UI or generated-asset regression protection |
| `references/playtest-bot.md` | release-ready gameplay claims, difficulty and fairness checks, or a loop never driven by scripted input |

## QA pass

Use the full QA pass when verifying a whole game build or release. For narrow edits or a scoped playtest, select checks covering the requested behavior, states, and target viewports. Reuse valid specialist evidence from the same code revision; the lead owns one consolidated pass. Repeat only after relevant changes, failures, or unresolved concerns. An explicit desktop-only scope does not require adding mobile gameplay.

1. Install dependencies, run build and typecheck, start the dev or preview server.
2. Open the browser target and capture console, page, and network errors.
3. Confirm non-blank, visually varied canvas pixels.
4. Capture active play on each target viewport (desktop and mobile by default), not just the title screen.
5. Exercise the main input and declared core-loop outcomes. Verify applicable completion, fail/retry, undo or continued play, and the changed behavior. For discrete-action games, apply the state/interaction checks in `threejs-gameplay-systems/references/genre-design.md`; screenshots and test hooks alone cannot substitute for actual input.
6. Check HUD text fit, safe areas, touch targets, responsive layout and applicable access/comfort conditions from `references/release-checks.md`. Include those checks in narrow UI, input, or VFX changes when affected; reuse valid specialist evidence.
7. When audio changed: user-gesture unlock, SFX triggers, ambience loop start and stop, pause and restart cleanup, mute and volume, decode errors.
8. Decide on a visual test harness. For premium, release-ready, UI-heavy, or generated-asset work a harness is usually worth it; say so either way.
9. Run a genre-appropriate bot playtest for release-ready gameplay claims and report its metrics JSON. Adapt `tests/bot-playtest.template.ts` (the scaffold arena example) to the declared loop and assertions in `references/playtest-bot.md`, not merely its input script.
10. When animation or signature multi-phase VFX changed, capture a short unpaused sequence and inspect locomotion, clip transitions, feet, rig deformation, VFX anticipation → impact → aftermath timing, selective bloom readability, and attack/contact sync using `references/visual-test-harness.md`.

Screenshots alone do not cover gameplay changes.

## Canvas inspector

```bash
node <this-skill-dir>/scripts/inspect-threejs-canvas.mjs --manifest artifacts/evidence.json --url http://127.0.0.1:5188 --seed 42
```

Declare the pass's viewport/state pairs in `artifacts/evidence.json` first, with a fresh run ID; the format and the test-hook contract are in `threejs-game-director/references/evidence-manifest.md`. One command captures every declared pair in a single browser and prints one line per capture: PASS/FAIL, GPU, pixel metrics, over-budget rows, error counts, and the report and screenshot paths. Open a report file only when its line needs more detail. Include all requested states; do not remove a failing slot to make the manifest pass. For a one-off check, `--state <name> [--mobile]` captures a single view, and omitting `--state` checks only the current view. Scaffold games have their own copy as `npm run inspect:canvas`.

The metrics are the Measured Evidence for the visual scorecard in `threejs-aaa-graphics-builder/references/visual-scorecard.md`. Over-budget rows need a documented tradeoff, and blank-canvas or error conditions exit non-zero.

## Release pass

For requested build delivery or release preparation, inspect package scripts, Vite config, base path, and public assets → gate debug UI, logging, and test helpers → run the production build and preview it on a static server → check the built output on target viewports → review bundle and large assets → document the deploy command, host assumptions, and residual risks.

## Report

Lead with the result and unresolved defects. Put the detailed commands, manifest, captures, motion evidence, controls exercised, issues fixed, and deployment notes in the project's evidence report. Include the harness decision and bot metrics when in scope. Return the artifact path to the lead; passing pixels and acknowledged state hooks do not establish aesthetic quality or successful gameplay by themselves.
