# Play record

Keep the record with the game. Use a few lines for a small game. For longer work update the existing project note or `artifacts/game-progress.md` at meaningful changes. Keep evidence outside packaged resources.

## Working state

- **Intent and limits.** Cite the adopted brief or relevant decision and version. Keep exact constraints, exclusions, assumptions, superseded choices and questions with the work they block.
- **Current version.** Record game location, revision including local changes, entry point, targets, controls, latest verified checkpoint and how to launch or recover it. Preserve unrelated changes. Keep credentials and unrelated private material out of notes.
- **Coverage.** Give each required behavior a stable ID. Include the improvements the user requested and the working behaviors they want kept. Check the list against the request before judging a candidate.

| ID and target | From and action | Expected change, cue and continuation | Before | After and evidence |
| --- | --- | --- | --- | --- |
| One row per promise and environment | State, seed, controls | Include a result that would disprove success | Revision, observation, run path | Revision, PASS / FAIL / NOT RUN, observation, run path |

## One entry per meaningful attempt

1. Record the observed problem, likely cause, proposed change and how the result should differ. Identify the comparison version and what must stay intact.
2. Save the candidate separately or keep a scoped diff. Record its revision and a fresh run directory. Compare the same moment on the original path. Exercise a second meaningful variation. Record both outcomes, including errors and missing evidence.
3. Decide to keep, revise or discard the change. State why, which version is now active, and what needs retesting. A preferred version can still have open requirements. Never reset a whole workspace to undo a trial.
4. Update completed work, defects, next action, outstanding task IDs, checkpoint paths and any obsolete outputs. Resume pending work by checking its state before submitting another job. Use background execution only where supported.

With structured QA, give each run a new plan and run ID. Keep check IDs and expectations stable for preserved behavior. Add new requirements explicitly. The QA helper's optional `--baseline-plan` compares coverage against an earlier plan. Check each run's results and inspect the actual evidence separately. Record an intentional scope change and start a revised comparison when expectations must change.

## How to decide

- **Untimed route puzzle.** At a fork, two legal moves look like blocked water. Try a cue on each legal exit. Repeat the original route, then restart and take the other. Check a rejected move leaves the state intact. If a cue points through an obstacle, correct its source and replay both routes. Completion on one side leaves the other unverified.
- **Real-time collection game.** The final pickup blends into routine feedback. Change the last cue. Compare the penultimate and final pickups using the original controls, then repeat with the other supported input. Inspect the timer, score and next action. If instructions change, check what each player sees and what assistive technology receives. Completing the game can miss an incorrect control description. Use unpaused footage for timing claims.
- **Open-ended building.** Repeat a placement and verify that its effect persists. Try cancelling, then place somewhere else. If the new preview spends a resource on cancellation, resolve that regression before keeping it. Judge the improvement against the intended choice and feedback.

For a subjective change describe the visible or audible difference at comparable moments. Record uncertainty or a tie when the evidence is inconclusive. Treat player feedback as a separate observation. A scripted run cannot establish enjoyment.
