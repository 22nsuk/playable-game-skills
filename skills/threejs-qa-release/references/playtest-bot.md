# Bot Playtest

Automated playtests drive the game through scripted real input and measure whether its declared loop works: accepted actions, intended progression or world changes, continued responsiveness, and error-free runtime. Use this for release-ready gameplay claims and difficulty/fairness verification. Canvas inspection proves rendering, not gameplay; a bot proves only the behaviors it actually exercises.

## Prerequisites

- `window.__THREE_GAME_DIAGNOSTICS__` (or equivalent read-only test observation) publishing the state needed by the declared checks. For the arena template this is frame, score, completion, and player position; for discrete games expose the relevant board/turn/resources, accepted/rejected action outcomes, and available next actions. Do not add fictional scores or avatar coordinates.
- `window.__THREE_GAME_TEST_HOOKS__` with at least `seed()` and `setState()` for reproducible runs. The scaffold exposes both in development only. Separately exercise the production build through player controls. See the director's `references/evidence-manifest.md`.
- All gameplay randomness seeded, with its generator state in the run when it affects the outcome — otherwise bot metrics are noise.

## Setup

Copy the packaged **real-time arena** template when useful, then adapt both observations and assertions (or write a genre-appropriate equivalent):

```bash
cp tests/bot-playtest.template.ts tests/bot-playtest.spec.ts
npx playwright test tests/bot-playtest.spec.ts
```

Declare expected inputs, outcomes, and acceptance thresholds before running. Adapt `INPUT_SCRIPT` to controls and level layout: runners switch lanes, arena games sweep the play space, tower defense bots build and start waves, tile puzzles select and place legal tiles then attempt illegal placements. Game-specific hooks may set up later states, but separately exercise actual player controls; do not use hooks to fabricate progress. Use bounded waits for observable resolution/feedback instead of assuming a fixed sleep proves a turn completed.

## Metrics And What They Mean

Choose metrics for the actual loop; do not relax applicable assertions to obtain a pass. The following are real-time arena metrics, not universal game requirements.

- `framesAdvanced` — the loop survived the whole run; a stall here is a crash or frozen loop.
- `distanceTravelled` — input responsiveness; near-zero under held keys means broken input mapping.
- `scoreAfter - scoreBefore` and `stepOfFirstScore` — objective progression and how quickly a naive player finds it. If a known scoring input sequence does not score, diagnose the input, setup, or objective rather than accepting the result.
- `softlockWindows` — sampling windows where frames advanced but held input produced neither motion nor progress. Repeated windows indicate stuck-on-geometry, dead input states, or unrecovered fail states.
- Time-to-first-fail (games with fail states) — add a scripted "reckless" run that seeks hazards and assert the fail state triggers and the retry path restores play; a required fail state that never triggers or required recovery that cannot restore play is a release blocker.
- Console/page errors — must be empty for the full run.

For turn-based, puzzle, placement, or discrete cozy/sandbox games, implement the applicable checks from `game-design/references/genre-design.md`:

- Record attempted and accepted actions and before/after rule state; assert the expected valid transition, rejection (or explicitly designed penalty), and a subsequent legal action. Check canceled previews and duplicate/stale input where supported. Validate observable feedback and real input, not just direct calls to the rules.
- Replay a short known sequence from the same seed and initial state. Compare rule outcomes; assert idle invariance for untimed actions and the designed clock behavior for time-driven growth. No expected transition after a known valid action within its resolution bound is a possible softlock; intentional waiting, a stable board, or no avatar motion is not.
- Exercise actual completion, no-legal-move, retry, undo, save/resume, or continued play according to the design. For open-ended play, a meaningful authored world change followed by another valid activity is progress. Do not require score growth, elapsed-frame counts, movement, defeat, or a faster player unless these are part of the rules.
- Preserve the real-time checks for hybrid game components. Report inapplicable metrics with reasons, and missing applicable evidence as unverified. Do not count omitted applicable assertions as passes.

## Headless WebGL Caveats

- Launch Chromium with `channel: 'chromium'` (the scaffold config and the inspector do). Playwright's default headless shell has no GPU backend and silently renders on SwiftShader (CPU), about 4x slower, so its FPS numbers mean nothing.
- Check the report's `gpu` block before citing FPS or frame time. If `softwareRendered` is true, those numbers are not performance evidence; pixel, budget, and functional checks still hold. Fix it with `npx playwright install --no-shell chromium` rather than caveating the number.
- Run WebGL suites with `workers: 1` (the scaffold config does). Parallel contexts contend for the GPU, so game time drifts from wall time and timed phases and baselines flake.
- Headless FPS on a real GPU is a desktop signal, not a phone. Validate mobile performance on real hardware.

## Difficulty And Fairness Signals

When tuning difficulty or comparing options, set targets, check the bot and judge samples as described in `game-design/references/balance-tuning.md`. For reaction-driven difficulty, compare two input skill levels (e.g. reaction delays of 0ms and 300ms) using survival/progression outcomes; investigate absent or impossible pressure when the design requires it. For untimed strategy/puzzles, compare deliberate action sequences (e.g. known valid solution vs a poor move) and rule outcomes, not reaction speed. For relaxed play, check affordance clarity and continued interaction without manufacturing a difficulty curve. Report the relevant comparisons when difficulty tuning is in scope.

## Reporting

Include in the QA evidence: the JSON report attachment (inputs, applicable before/after metrics, transitions, responsiveness/softlock observations, errors), initial state and seed, and pass/fail per assertion. Report the bot playtest decision like the visual harness decision: added / extended / skipped with reason.
