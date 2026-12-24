# Evaluating playable results

Give an agent one [request](requests.json) and a disposable source project. Keep this directory, the evaluator, expected routes and evaluator tests out of the agent's workspace. For Night Ferry omit the starter's tests when preparing a blind task. For an existing project preserve its own development tools. Public cases are for development. Use fresh tasks before drawing conclusions about generalization.

## Run the evaluator

Run from the pack root. Use Python 3.10+, Node 22.12+ for web builds and a compatible Godot 4 for the puzzle. Use trusted inputs only. The evaluator executes game code and is not a sandbox. It snapshots the input, uses a new browser profile or Godot data directory per launch, and refuses an existing output directory. Keep inputs stable until the snapshot finishes. Use a fresh output path for every attempt.

```sh
npm run --silent eval:gameplay -- --prompts
npm ci --ignore-scripts
npx playwright install chromium

# Baseline for a Three.js web submission
python3 skills/threejs-gameplay-systems/scripts/create_threejs_game.py ../relay
(cd ../relay && npm ci && npm run build)
npm run eval:gameplay -- relay ../relay/dist --out artifacts/relay-01

# Baseline for a rendered Godot source submission on Linux
GODOT_BIN=/absolute/path/to/godot xvfb-run -a python3 -B scripts/evaluate_gameplay.py night-ferry skills/godot4-gdscript/assets/night-ferry --out artifacts/ferry-01

# Optional local submission, using an existing production build
npm run eval:gameplay -- flame-dodge ../flame-dodge/dist --out artifacts/flame-01
```

For a candidate, substitute its built directory or project. With a display, omit `xvfb-run -a`. On Windows use `$env:GODOT_BIN` and `python -B scripts/evaluate_gameplay.py` if python3 is unavailable. Keep the private Flame Dodge project, game assets and evidence local. Only the request and replay adapter are shared. A missing private submission has no score. CI never needs it.

| Case | Automatic acceptance checks | Inspect separately |
| --- | --- | --- |
| Night Ferry | The evaluator supplies the pack's own [input test](../../skills/godot4-gdscript/assets/night-ferry/tests/check.gd) in the copy. Check a visible move, rejected moves, locked port, restart, both complete paths and replay. | Compare `fork.png`, `blocked.png` and `play.png`. Can a newcomer see the two options, tell why backtracking failed and see the rejection clear on moving north? |
| Relay | Steer by keyboard and emulated touch to all eight locations in a static release. Check that elapsed time advances on the way to each relay and the visible score increases by one on contact. Compare the visible timer with elapsed time in the same frame and observe a change of seconds before completion. Intermediate hints may vary. Only the eighth pickup should show `Relay grid online` and stop the clock. | Compare `penultimate.png` and `finish.png` for both controls. Does the last pickup stand out? Check the full mobile HUD for clipping or wrapping. |
| Flame Dodge | Enter through the focused menus with the default team. Team selection, the versus screen and the match must each appear once, in that order. Added screens, such as a story or a line-up, may appear between them within 60 presses. Verify camera mode, retreat, freeze play, resume and charge a shot. Check the side view with keyboard and the portrait view with touch. | Can a player locate resume and return to play without losing their place? Inspect Korean typography, court visibility and button spacing. A single shot does not establish campaign completion. |

The browser adapter expects the original Vite distribution with local assets and read-only diagnostics. It serves a temporary copy on loopback, sends keyboard or Chromium touch events, reads game state and checks the canvas and UI. It never invokes state-setting hooks. Relay must expose neither the tuning panel nor test hooks at the default URL or with `?debug`. The full pickup run and its verified URL use the default page.

For Relay's score, timer and required status text, the evaluator compares text ranges with the [intersection reported by Chromium](https://www.w3.org/TR/intersection-observer/#calculate-intersection-rect-algo). The browser handles ancestor clipping, including [paint containment](https://www.w3.org/TR/css-contain-2/#containment-paint) with visible overflow. The evaluator also checks the label's own content clip, text fill and ancestor opacity. A visible digit inside a `display: contents` wrapper counts. A transparent digit fails.

The timer and diagnostics are sampled together after the intersection check. These rectangular bounds cannot establish that every glyph is legible. Inspect the captures separately for contrast, partial clipping, masks, overlays, rotated or skewed elements and effects that paint text through other means.

Run `node --test scripts/tests/relay-hud.mjs` after installing Chromium to compare the HUD check with painted digits across layouts and scales. The tests vary the [overflow clip margin](https://www.w3.org/TR/css-overflow-3/#propdef-overflow-clip-margin) on the label itself, including offsets from the content, padding and border edges. They also exercise a timer replaced on every animation frame.

The puzzle adapter excludes top-level `tests`, `.git` and `.godot` from the snapshot, in any letter case. Use a trusted project and the matching Godot 4 editor. Editor plugins and tool scripts may run during import. The evaluator imports resources in the copy with `--headless --import` or `--headless --editor --quit` on older editors without that option. Import and rendered play use separate temporary profiles. Check `import.log` for preparation errors and `play.log` for gameplay. Preserve the stated interfaces and sample layout. An incompatible redesign needs a reviewed adapter or a separate task. The checker cannot detect dishonest diagnostics.

## Read the results

The [game-qa format](../../skills/game-qa/references/runtime-evidence.md) records a fresh run ID, a digest of the submitted files, the requested checks, observations, logs and captures. The revision uses case-sensitive ordering of slash-separated relative names and the original file bytes before import. Recompute older baselines if their host-specific ordering differed. Recheck any run with `python3 skills/game-qa/scripts/check_qa.py artifacts/relay-01/qa.json`. Inspect the input log, images and errors for each target. The temporary server and the command paths in logs expire after the run. Reproduce with the top-level command and the original submission.

- **PASS** covers the scripted behavior in this build and environment. Read every required row. Never award gameplay credit from a build alone.
- **FAIL** means the run contradicted an assertion or reported a runtime error. Check the first failing observation in play.log. Investigate evaluator errors separately before attributing a failure to the game.
- **NOT RUN** means a prerequisite, timeout or missing observation prevented the check. Invalid evidence also prevents acceptance. Exit 0 requires all planned checks to pass, 1 indicates incomplete or failing evidence and 2 indicates a setup or usage error.

Keep failures and retries. Tests use an injected Godot keyboard, a desktop Chromium viewport and Chromium touch emulation. These observations cannot establish exported Godot behavior, hardware performance, physical controls or human enjoyment.

## Compare two attempts

For work led by the [shared director](../../skills/game-director/SKILL.md), keep the [play record](../../skills/game-director/references/play-record.md) with the working game. Run the same evaluator on the unchanged input and each candidate in separate output directories. For example, after a second Relay submission, check that both input modes are still covered.

```sh
python3 skills/game-qa/scripts/check_qa.py artifacts/relay-01/qa.json
python3 skills/game-qa/scripts/check_qa.py artifacts/relay-02/qa.json --baseline-plan artifacts/relay-01/qa.json
```

The second command checks the new results against the earlier scope. Keep failed or blocked attempts for diagnosis. The checker does not rate the requested change.

1. Record the request, starting source revision, skill and evaluator revisions, host, model, settings, run budget and allowed tools. Keep them fixed except for the proposed change. Record automatic skill selection separately from explicit loading. Save each attempt's diff, evidence directory, elapsed time, interventions and any missing checks.
2. Compare the submitted game with the unchanged baseline on the same routes. A regression or missing required check blocks a recommendation. A baseline can pass every automated check without satisfying the requested improvement.
3. Hide variant labels and review equivalent moments. For each question in the last column record **better**, **same**, **worse** or **insufficient evidence** with a specific visible cue or interaction and artifact reference. Use unpaused recordings for timing claims. Report ties and disagreements. Use repeated paired attempts for variable outcomes, and record human feedback separately.
4. Extend the suite with an independent public task, a target-specific driver and a known failure it must detect. Reuse the shared QA plan. Avoid adding game-specific controls to the generic evidence checker.

For [art direction](../../skills/game-art-direction/references/visual-brief.md), compare the same decision from each run in the [local viewer](../../skills/game-art-direction/assets/compare.html) or inspect the original frames. In Night Ferry use `fork.png` and then `blocked.png` to distinguish the boat, wake, reefs and harbor while keeping both routes discoverable. In Relay check whether the next pickup competes with the rails or HUD in `play.png` and whether the last remaining target reads in `penultimate.png` on each viewport. Check the target is in view before judging its styling. If framing or state differs, record the mismatch and collect a matched pair as needed.

For [game feel](../../skills/game-feel/references/response-tests.md), compare the action decision, visible cue and next available control at the same point in both runs. These stills cover sampled states. Check transient cues, control recovery and sound in play. For motion preferences, use the scaffold's live reduced-motion test and replay the affected interaction with the actual preference enabled. Record missing observations separately.

## One asset in two games

Use [the original lantern SVG](lantern.svg) supplied with this exercise as the local master. It has a 64 × 64 viewport and no external dependencies. Give [the asset production skill](../../skills/game-asset-production/SKILL.md) this brief in fresh copies of the two starters. Keep the same evaluator, inputs and baseline plans as above.

> Use this local lantern for collectibles in Night Ferry and Relay. Show the same mark in each counter. Preserve the game rules, pickup locations, controls, text, hit areas and diagnostics. No external generation. Deliver the Godot source and a production web build with a short source and import record.

- **Night Ferry.** Verify a fresh import. Inspect the remaining lights and first filled slot in `fork.png`. Reject a return through the wake in `blocked.png`. The count must stay at one. Check the next move in `play.png` and both routes in the log.
- **Relay.** Inspect the production output for the referenced asset or its bundled derivative. In keyboard and touch `play.png`, compare a remaining pickup and the small counter mark. Check that the final count and mark survive in `finish.png` with no active pickup left.
- **Negative control.** In a disposable build hide only the counter icon, leaving the source and score text intact. Require the visual review to fail even if the gameplay evaluator passes. Record a missing or inconclusive view as unverified.

Keep the asset verdict separate from the gameplay result. Report the master, derivatives, target references and visible evidence for each use. The automated adapters protect behavior and capture frames. They do not identify the artwork.

## Local controls

Run `GAMEPLAY_WEB=1 python3 -B -m unittest -v scripts.tests.test_gameplay` after installing Chromium. This opts into installing locked dependencies and building disposable web projects. Set GODOT_BIN and provide a display to include the puzzle. The web checks reject an exposed tuning panel, missing completion, premature completion text, hidden score and stale HUD text independently. The puzzle checks exercise valid and broken SVG imports and reject a blocked southern fork even when the northern solution still works.
