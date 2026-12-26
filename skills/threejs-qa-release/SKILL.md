---
name: threejs-qa-release
description: "Check a Three.js browser game or web build with real input, screenshots, bot runs and release checks before calling it done; not native QA or bug triage."
---

# Three.js QA Release

Apply `game-qa` for the shared scope, player actions, expected outcomes and per-target verdicts. This skill adds the Three.js web checks to that same pass. If the shared skill is unavailable, use the project's acceptance criteria and report each check as PASS, FAIL or NOT RUN. A playtest alone is report-only.

## Target scope

Use these checks for the requested Three.js web target, including Expo Web when applicable. For a WebView, browser evidence covers only the web game inside it, not the native host's lifecycle, device integration, or release. For an Expo/React Native native target, use the project's own device or simulator checks; do not substitute a web run. Mark inaccessible target checks NOT RUN.

Resolve `<this-skill-dir>` and local references from the actual loaded skill file; resolve sibling skills beside it before using runner-discovered alternatives. Run the inspector from the game project with its npm dependencies installed, when the host exposes a compatible Node.js, browser, and accessible server. If a runner preview permits real interaction, use it for the checks it supports and identify any missing diagnostic or device coverage. If no compatible browser is accessible, deliver exact deferred commands and mark runtime checks NOT RUN; do not infer them from static analysis.

## References

| File | Read it when |
| --- | --- |
| `references/release-checks.md` | mobile or large-display verification, first visits to new screens, access and comfort, UI/input or motion changes, production release, performance evidence, or release-failure traps |
| `references/visual-test-harness.md` | screenshot baselines, visual regression, UI or generated-asset regression protection |
| `references/playtest-bot.md` | release-ready gameplay claims, difficulty and fairness checks, or a loop never driven by scripted input |

## QA pass

Apply the affected subset for a narrow edit or scoped playtest. Use the full pass for a complete game or release. Respect explicit desktop-only scope.

1. Install dependencies, run build and typecheck, then start the appropriate runtime. For release verification, use the built output as described in [Release pass](#release-pass), not the dev server.
2. Open the browser target and capture console, page, and network errors.
3. Confirm non-blank, visually varied canvas pixels.
4. Capture active play on each target viewport (desktop and mobile by default), not just the title screen.
5. Exercise the shared gameplay cases through the supported pointer, keyboard or touch controls on the target viewports. Check browser errors again after input, including recovery and continuation.
6. Check HUD text fit, safe areas, touch targets, responsive layout and applicable access/comfort conditions from `references/release-checks.md`. Include those checks in narrow UI, input, or VFX changes when affected; reuse valid specialist evidence.
7. When audio changed: user-gesture unlock, SFX triggers, ambience loop start and stop, pause and restart cleanup, mute and volume, decode errors.
8. Decide on a visual test harness. For premium, release-ready, UI-heavy, or generated-asset work a harness is usually worth it; say so either way.
9. Run a genre-appropriate bot playtest for release-ready gameplay claims and report its metrics JSON. Adapt `tests/bot-playtest.template.ts` (the scaffold arena example) to the declared loop and assertions in `references/playtest-bot.md`, not merely its input script.
10. When animation or signature multi-phase VFX changed, capture a short unpaused sequence and inspect locomotion, clip transitions, feet, rig deformation, VFX anticipation → impact → aftermath timing, selective bloom readability, and attack/contact sync using `references/visual-test-harness.md`.

Screenshots alone do not cover gameplay changes.

## Canvas inspector

This example uses the scaffold's development server. Keep named states, seeds and hook-driven bot tests on a build with test hooks. Pin each manifest's `targetUrl` to its exact `--url` and keep separate run IDs and paths for development and release.

```bash
node <this-skill-dir>/scripts/inspect-threejs-canvas.mjs --manifest artifacts/evidence.json --url http://127.0.0.1:5188 --seed 42
```

Declare the pass's viewport/state pairs in `artifacts/evidence.json` first, with a fresh run ID; the format and the test-hook contract are in `threejs-game-director/references/evidence-manifest.md`. One command captures every declared pair in a single browser and prints one line per capture: PASS/FAIL, GPU, pixel metrics, over-budget rows, error counts, and the report and screenshot paths. Open a report file only when its line needs more detail. Include all requested states; do not remove a failing slot to make the manifest pass. For a one-off check, `--state <name> [--mobile]` captures a single view, and omitting `--state` checks only the current view. Scaffold games have their own copy as `npm run inspect:canvas`.

The metrics are the Measured Evidence for the visual scorecard in `threejs-aaa-graphics-builder/references/visual-scorecard.md`. Over-budget rows need a documented tradeoff, and blank-canvas or error conditions exit non-zero. The saved image shows the page as the player sees it. The metrics come only from what the first canvas paints. A HUD, page background, border, rounded corner or letterbox around an empty canvas does not count, even when CSS scales or turns it. A drawing that exists only within 2 px of the visible canvas edge does not count either, unless that edge is the page edge. `reason=canvas-moved` means that the canvas kept moving for two seconds. Stop that motion in `setPausedForScreenshot` and capture again. `budget=not-reported` means the game published no renderer numbers. It is not a budget pass.

## Release pass

For the bundled scaffold, run `npm run verify:release` with port 4188 free. It builds, starts a fresh preview, and runs `tests/release.mjs` against that preview. It names the folder in `.test-runs/` where it ran. That folder stays complete, with the build it tested in Vite's `build.outDir` (`dist/` by default) and the canvas reports and screenshots in `test-results/`. Check them there. If the check passed, deliver that build folder, not the sources around it. The project's own `dist/` stays as it was. Adapt the keyboard and touch pickup assertion to the actual game. The smoke test covers one interaction. Exercise the remaining release paths through player controls. Keep `npm run verify:visual` results separate. They come from the development version on port 5189, which has test hooks. Both commands run in a copy of the project. In an existing project whose tests start or reuse a live-reloading server, give them a fixed copy or build before a long run. Run the tests, their expected values and their settings from that copy too. A fixed game checked by tests that changed midway proves nothing.

For requested build delivery or release preparation, inspect the project's build scripts, output, and deployment configuration. Gate debug UI, logging, and test helpers, then build and use the project's production preview command or a compatible local runtime. Use a static file server only for fully static output. If the build includes a server bundle, run it with the client output and exercise applicable API or server-rendered paths; the output label alone does not establish that a build is static. Mark any required production path you could not exercise NOT RUN.

Check the built output on target viewports, review bundles and large assets, and document deploy commands, host assumptions, and residual risks. See `references/release-checks.md` for the release checklist.

## Report

For a shared QA plan, use `game-qa/references/runtime-evidence.md`. Record each browser configuration as web and keep its exact verified URL. For example, after a successful scaffold release smoke test, retain the Playwright log, that project's `canvas.json` and `after-pickup.png` before the next run. Record the keyboard or emulated touch action and observed relay count change for the play check. Inspect the image and error arrays. Keep the director's capture manifest and checker separate for viewport/state coverage. The common checker does not validate canvas metrics, hooks or the Three.js release gates.

Lead with the result and unresolved defects. Put the detailed commands, manifest, captures, motion evidence, controls exercised, issues fixed, and deployment notes in the project's evidence report. Include the harness decision and bot metrics when in scope. Return the artifact path to the lead; passing pixels and acknowledged state hooks do not establish aesthetic quality or successful gameplay by themselves.
