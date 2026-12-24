---
name: game-feel
description: "Add, retime, speed up or tune a player action, its controls, timing window or feedback in any engine; not rules, isolated asset work or playtests alone. Use for a new dash, parry or combo, sluggish steering, missed jumps, input buffering, movement weight, weak hits, unclear rejection or cues lost with reduced motion."
---

# Game Feel

Make the player able to tell what happened to an input and what they can do next. Work in the chosen project, engine version and runtime with its own tools. This workflow works independently. Reuse an existing play record and verification pass.

## Pick one moment

For a focused change, start with the reported interaction. For a new game, try the primary action in the first playable scene. For a broader polish pass include common actions, costly mistakes and transitions back to control. A request for advice, critique or testing alone ends with the requested observations or recommendations.

1. **Play first.** Reproduce with the actual control from a known state. Preserve a comparable run on the current build. Name the intended feel in observable terms, such as “on reversal the rider leans into the turn before leaving the lane.” Preserve deliberate weight, difficulty, timing windows and input mappings unless the request changes them.
2. **Trace the action.** Follow press, hold, release or cancel through the input owner, eligibility, accepted, pending or rejected decision, committed state, first perceptible cue and next legal action. Check the player's view alongside the game state. A wind-up can acknowledge a press before the hit is confirmed. A preview can show a possible placement before spending anything.
3. **Locate the first mismatch.** Compare a successful attempt with a nearby rejection, interruption or alternative. Predict one change and the observation that would disprove it. If play is blocked, record the gap and distinguish code findings from observed behavior.

## Tune the cause

Use the relevant [response tests](references/response-tests.md) for detailed probes, timing examples and comparisons. Start with the earliest broken step.

| Symptom | Check and change |
| --- | --- |
| Presses vanish, stick or fire twice | Trace UI ownership, sampling, buffering, duplicate handlers and releases. Consume one discrete intent once. Cancel stale work on interruption and retry. Keep other active input sources intact. |
| Movement feels late or weightless | Compare start, release, stop and reversal against a world landmark. Separate controller response, animation and camera lag. Change one curve or threshold at a time and preserve traversal reach. |
| An action looks successful when it failed | Distinguish selection, preview, pending, commit, rejection and recovery. Show a reason or a legal alternative. Keep costs, turns, progress and repeat behavior faithful to the rules. |
| A hit, pickup or result is hard to read | Align the main cue to the authoritative outcome. Distinguish miss, routine contact and decisive events. Try a local change in pose, shape or state text first. Layer motion, sound or optional haptics only when they convey useful information. |
| Feedback hides the next decision | Check framing, aim, overlapping effects, cue duration and control recovery. Keep input and essential state readable through camera motion, pause and transitions. |

Use the project's engine workflow for APIs and event order. A visual change should leave collision, simulation time, random outcomes and save state intact. Treat buffering, grace periods, hitstop and other changes to legal actions or time as gameplay decisions. Keep untimed, turn-based and open-ended play free of invented deadlines, losses and scores.

## Replay and report

- Repeat the same action on the affected target. Vary a meaningful boundary such as early versus late input, touch cancellation, direction, retry during contact or a rejected move followed by a legal one. For an action offered only for a moment, use the timed-window test. Confirm both the result and the next action.
- For affected cues, try muted sound, absent vibration and the live reduced-motion setting. Preserve meaning without relying solely on color, sound or motion. Replace unnecessary flashes and check overlapping effects in ordinary play too. Capture stabilization alone cannot establish the player experience.
- Keep a change when the intended difference is observable and protected behavior still works. Repair regressions or safely undo only your own change. Use the project's tests, and record the before and after evidence, tradeoff and any missing checks. Keep player opinions separate from measured results.
- Use a short inline report for a small fix. Give the input, observed difference, counterexample tried and remaining uncertainty. Use unpaused sequences for timing and motion, real audio for audible claims and the appropriate hardware for device claims. Stills show appearance and logs show state. Neither establishes perceived responsiveness alone.

**Next in a larger job.** Before changing rules, difficulty or AI strength, load the game-design skill. Before measuring or reporting that the change works, load the game-qa skill. Do this only when the job continues there, the skill is available and it is not already in view. A single tuned action with its own check ends here.
