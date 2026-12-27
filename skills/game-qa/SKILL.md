---
name: game-qa
description: "Playtest, measure performance, verify a build, confirm that a game works or brief a reviewer, in any engine; not fixes or design critique. Use for real-input checks, headless rule tests, saved-data checks, target-specific coverage and QA reports. Keep repairs and publishing separate unless requested."
---

# Game QA

Verify the requested claim on the actual target. Use the project's engine, version, build instructions and test tools. Combine this workflow with a matching platform specialist when available. This skill also works alone.

## Set the scope

- For evidence review, inspect supplied results and gaps. For a plan only, propose cases and stop. For a playtest or verification request, run the authorized checks and report findings. Preserve the game, saves and release settings. Avoid source edits, new test hooks, uploads and deployment unless requested. Use disposable profiles for destructive game actions.
- Resolve the game and requested target before running. Separate web content from its native host, simulator from device, and development from the delivered build. If a required tool or target is unavailable, continue independent checks and report the blocker and next reproducible step.
- For a narrow fix, cover the changed behavior and nearby regressions. For a full game, include build, launch, active play, applicable outcomes, recovery or continuation, and each supported target. For release, exercise the actual packaged output in its intended environment, including required services. A build alone covers compilation or packaging only.
- To brief a reviewer, quote the user's request in the user's words. List what the user approved and what you decided yourself under separate headings. Ask whether each decision still serves the request and what it takes away from players, besides asking for defects.

## Exercise the loop

Start with the accepted rules and existing tests. For each case record the starting state, player action, expected transition and feedback, actual result and next legal action. If expectations are unclear, separate observations from assumptions. Keep failure reproduction steps and relevant errors through the end of play.

- Drive real controls manually or via input automation. Setup hooks can reach a state and diagnostics can observe it. Direct state writes cannot establish that a player can reach it.
- **Real time.** Check responsiveness, timing, contact, progress and stalls under representative pressure. Exercise failure and retry when designed.
- **Discrete or untimed.** Try a legal action, rejection or cancellation, duplicate input and another legal action. Check costs and resolution order. Verify idle invariance only when the rules call for it. Replay from the same starting state when determinism matters.
- **Open-ended or hybrid.** Demonstrate a meaningful change and another available activity. Check each cadence, control handoff and persistence. Require only outcomes the game defines.
- **Control response and feedback.** Compare a success with a nearby miss, rejection or interruption and try the next action. Check the cue against the state at each step. Verify critical cues with reduced motion and sound off when affected. Distinguish input arrival, simulation changes and perceived response. For timing claims use an unpaused sequence with identifiable endpoints.
- **New screen, mode or flow.** Finish it once and leave it midway once. Then start ordinary play and compare the HUD, camera, input and saves with a session that never opened it. Repeat after a retry, a reload and a changed selection. Every screen that shows the same choice must agree. Update tests and probes that follow the old route.
- **Both ends of the sizes.** Try the smallest supported size in each orientation, including short landscape where supported, and the largest display the game supports, such as a 2560x1440 monitor or a TV seen from the couch. Text and portraits must be readable at the normal viewing distance on both. A fixed pixel size or a low cap can pass on a laptop and fail on a large monitor. Include short-lived text such as speech bubbles and banners.
- **First visit.** Open each new screen once from a clean cache over a slow connection or slow storage. Watch for pictures or models that pop in. Request them while the previous screen is showing, or hold a finished placeholder. Local builds hide this. Whatever is prepared ahead must also fit when the player turns back, for example by replaying a cleared level, changing a choice or loading a save.
- **Saved data and settings.** After changing either, run the project's save and progression tests right then. Use the [saved data checklist](references/saved-data.md).
- **Asset changes.** Check source and dependency inclusion against the requested build. Start from a clean import or rebuild where relevant. Trigger the asset in play and look or listen for the right version, scale, timing and number of instances. Check a repeat, reload or other likely failure. Distinguish successful import, actual playback and packaged delivery.
- **Visual direction.** Check the intended focus and distinctions in the full player view at the target size. Match state and framing across attempts. Try a competing background, crowded state or alternate target. Identify the specific cue lost or preserved. A pixel change alone cannot establish an improvement.
- When affected, check focus loss, interrupted input, pause/resume, save integrity, UI readability and access, motion comfort, audio cleanup and performance during play. Inspect active frames for visual claims and an unpaused sequence for animation. Reuse evidence only for the same revision, build, environment and behavior.
- **Measurements and automated checks.** Prove that the tool can detect the difference before relying on its numbers. Run tests against a fixed build or copy whenever the source may change during the run. Keep the tests, their expected values and their settings fixed as well. A live-reloading server or editor can restart the game mid-test, and such a run gives no verdict. Name the one decision each measurement serves and stop when it is settled. Compare old and new in alternation and keep working on a busy machine. See [measuring on a shared machine](references/runtime-evidence.md#measure-on-a-shared-machine).

## Bind evidence to the target

Read [runtime evidence](references/runtime-evidence.md) for the target matrix, release decisions and the optional machine-checkable format. Use it for multi-target or repeatable checks when recording files is appropriate. Preserve existing project reports. For a small check or a read-only review, report the same facts inline.

- **Web** — verify the page actually reached, browser, viewport, input and errors. Browser emulation covers that browser configuration.
- **Native** — distinguish a desktop player, simulator or emulator, and physical device. Verify the right executable or package, OS, controls and lifecycle. An editor run covers only that environment.
- **Headless** — use rule assertions, replay results and logs. Leave rendered gameplay, player controls, audio and device behavior unverified. A browser running without a window can still provide web evidence if it actually renders and receives input.

For structured checks run `python3 <this-skill-dir>/scripts/check_qa.py artifacts/qa.json` from the game project. The helper checks declarations and supporting files. Review their contents and run any required platform checks separately.

For a replay with the same requirements, add `--baseline-plan <earlier-plan.json>` to detect lost or changed checks. Compare actual play and reported outcomes separately. See the runtime evidence reference for the matching rules.

## Report

Lead with scope and blockers. Give each target and required behavior a **PASS** for an observed match, **FAIL** for an observed defect or **NOT RUN** for missing or insufficient verification. Explain exclusions. Link logs, input steps, captures and reproduction details where available. Preserve failures even if a later check was blocked. Withhold a release recommendation while required evidence is missing or failing. Never infer a broader pass from another target or a green file check.

**Next in a larger job.** Before acting on a finding, load the game-design skill for rules or difficulty, or the game-feel skill for response. Do this only when repairs are in scope, the skill is available and it is not already in view. A playtest or review ends with its report.
