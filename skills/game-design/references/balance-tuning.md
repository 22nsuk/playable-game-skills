# Balance tuning

Use this when a change affects how hard, long or generous the game is, or whether one option beats the rest. It applies to real-time, turn-based and puzzle games. For relaxed play, check clarity and available activities instead of inventing a difficulty curve.

## Set the target before measuring

- Translate the user's words into a range. "About the same" becomes a small allowed change. "A little harder" becomes a drop with a lower and an upper limit. State which players and which part of the game must stay as they are.
- When the request is about how often something happens, such as more ambushes or fewer blocked moves, set a range for that frequency. If the game has a difficulty to protect, set a range for it too. Check early and late content, because a rate that suits the start can dominate the end. Also check the choices that depend on it.
- When asked to weaken a bonus, special state or stacked effect, measure ordinary play beside it. Set the range between the two and write down the smallest gap to ordinary play as part of the target. Where no number lies between them, as with an extra turn or a unique move, name the use that must survive. Among equally reliable values prefer the one that keeps more of the effect. If no value in the range keeps the gap, measure the nearest one that does as a separate candidate and report the conflict. A number the user set or approved changes only by the user's decision.
- Name whose difficulty it is. Content behind a gate, such as an unlocked mode, a post-game chapter or an expert deck, is played by people who passed the gate. Set its target for a bot or player profile that clears the gate in the version players have. An average newcomer profile does not describe them.
- Use the user's own results when they exist, or ask for them. They show which profile is closest to the real audience.
- Measure what players notice, such as completion or win rate, attempts, time, remaining resources or hints used. Add a spread check when characters, decks, factions or routes should stay comparable.
- Write the range down before the first run. A miss means changing the game or taking the evidence back to the user. Widening the range so that a result passes hides the miss. If the target really changes, record who decided it and why.

## Prove the instrument

Check a bot, simulation or probe before trusting its rates. Repeat this whenever the tool or the tested rule changes.

1. **Off.** Forbid the new ability. Its count must be zero. If only its effect is removed, count the effect instead, because the bot may still press the button. Declining an option must also leave no other input path that triggers it.
2. **On.** Force frequent use. The count and the expected side effects must rise.
3. **Same.** Compare the current version with itself on different seeds. The difference shows ordinary noise.
4. **Known.** Run the version players have now. Its results should match what is already known about it.

Read the side counts in every run, not only the headline rate. One impossible value, such as uses of a disabled ability, puts every rate from that tool in doubt. Fix the tool, then measure again. Confirm that the bot acts through legal player input with plausible reaction times. Exclude runs that crashed or never loaded and report how many there were.

## Spend runs in stages

Each run settles one decision. Name it and the stopping point first, and stop when it is settled.

1. **Scan.** Try a few well-separated values with small samples to find the direction and the strongest lever.
2. **Narrow.** Change one related group of values. Reusing the same seeds for the old and new versions helps to compare them side by side.
3. **Confirm.** Settle the values, then use seeds that played no part in tuning. Give the old and new versions different seeds when the helper below judges the change.
4. **Full pass.** Run every level, skill and option once near the end. Include more than one skill profile along the whole curve, not only at its ends. A curve can be on target for one profile and trivial for the people who play it. Rules changed later invalidate only the results that depend on them.

For a rate near 50%, about 400 independent plays give a margin of ±5 percentage points, 1,600 give ±2.5 and 10,000 give ±1. Aim for the middle of the range. A value resting on the edge will pass and fail as seeds change. Moving it inward is cheaper than adding plays. With many rows, expect an occasional borderline result.

## Judge the numbers

The bundled helper compares recorded counts with the targets. It runs no game. Adapt this example to your own metrics and save it with the project's evidence.

```json
{
  "version": 1,
  "controls": [
    {"id": "parry-off", "observed": 0, "expected": [0, 0]}
  ],
  "rates": [
    {"id": "first-level-newcomer", "successes": 1150, "trials": 2000, "target": [52, 62]},
    {"id": "last-level-regular", "successes": 760, "trials": 2000,
     "baseline": {"successes": 900, "trials": 2000}, "change": [-12, -2]}
  ]
}
```

```sh
python3 <this-skill-dir>/scripts/check_balance.py artifacts/balance.json
python3 <this-skill-dir>/scripts/check_balance.py artifacts/balance-2.json --previous artifacts/balance.json
```

- `target` is a percentage range. `change` is a range of percentage points against `baseline`. Use one of the two per rate. A single value such as `[100, 100]` can fail but never pass. Check an exact rule as a control when the file has other rates. If it is the only thing to verify, use a separate deterministic test, because the helper needs at least one rate.
- **PASS** means the whole 95% interval lies inside the range. **FAIL** means it lies outside. **UNDECIDED** means the sample cannot tell, and the helper suggests whether to move the value or add plays. Each interval covers its own row, not the whole file. A NOTE marks fewer than five successes or failures, or ten or more rates judged together.
- A failed control stops the judgement of every rate.
- `--previous` rejects a file that drops an earlier row or changes its expectation. The earlier file can be the plan written before the first run, without counts. If both files record a baseline for a rate, changed baseline counts print a NOTE and do not reject the file.
- Start a new file series when the user changes the target, when you correct a target you chose yourself because only removal would meet it, or when an exact rule moves to `controls`. A missed range alone is no reason. Leave the earlier files as they are and record what changed, who decided it and why. Before measuring again, write a plan with the new expectation and every other row and control unchanged. Pass that plan to `--previous`, not a file from the earlier series, which the helper would reject as invalid input.

Exit 0 means every row passed, 1 means a row failed or stayed undecided and 2 means the input was invalid. The intervals assume independent plays, including between a version and its baseline. Results from shared seeds need a paired analysis. The helper cannot tell whether the counts are real or whether the metric matters to players.

## Listen to players

- Bot skill levels are labels, not people. Put reported results beside the bot's curve, for example "level 1: three wins, no losses. Level 5: one win, three losses." Find the bot setting that resembles that player and judge the next version from there.
- When players say the game became too easy and the bot disagrees, treat the player's report as the finding. Recheck what the bot does that people do not, such as perfect timing or ignoring an escape.
- Look for a dominant option by comparing choices under the same conditions. Similar averages can hide one that wins everywhere or never helps.

Report the old and new values side by side with the target, sample, seeds, control results and uncertainty. Say that a bot produced them. Show the rate for each level, chapter or opponent beside any average, because an average hides a spike. If you left out a cue, hint or option because it would change the difficulty, say whether that was measured or assumed. List the player groups and modes that remain unmeasured.
