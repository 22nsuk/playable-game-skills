---
name: game-director
description: "Build, port or broadly upgrade a whole game in any engine; not focused edits, advice or QA alone. Also leads several features delivered together, overall polish and release preparation. Play the game, improve it and replay before delivery."
---

# Game Director

Own one playable result across design, implementation and verification. Keep the user's project, engine version, targets, quality bar, style, budget and language.

## Scope and authority

- Confirm the project, entry point and runtime. If they are unclear, use `game-router` or inspect the workspace, and ask about genuine ambiguity. For a port, name the destination and protect the source.
- A plan or critique ends with that deliverable. Testing or reviewing alone authorizes observation and reporting. A focused fix stays with its specialist and targeted checks, even in a premium game.
- Read adopted decisions first. Keep exact conditions, numbers and exclusions, and follow the latest correction. Ask about material conflicts and deferred choices before dependent work. Make routine reversible decisions yourself.
- Check actual authority for overwrites, external transfer, fees, release and deployment. A design, credential, example or earlier job grants none. Preserve user work and saves.

## Load the skill before its decision

This skill coordinates. The specialists hold the checks. Load each from beside this skill or the host's list before the first action in its row, or as soon as you notice the work began without it. Skip rows the request never reaches.

| Before you first | Load |
| --- | --- |
| Change rules, stats, difficulty, AI strength or progression, or design a tutorial or story | `game-design` |
| Set, extend or judge the game's look | `game-art-direction` |
| Source, generate, edit or replace an asset | `game-asset-production` |
| Add or retime something the player does, build a mode or opponent around a timed action, or fix sluggish controls, unclear outcomes, or impact and feedback timing | `game-feel` |
| Measure something, report that it works or brief a reviewer | `game-qa` |
| Implement for Three.js in a browser | `threejs-game-director` |
| Implement for Godot 4.x GDScript | `godot4-gdscript` |
| Implement for another engine or native host | The project's own instructions and tools |

- **Make loading the first step of each plan item.** Long sessions drop skill text, including this one. At the start, enter the remaining phases in the host's plan or todo list and open each item with the skill to load, such as "Load `game-design`, then tune difficulty". A name in brackets reads like a label and gets skipped. Always include the review and the handoff, as "Load `game-qa`, then brief the reviewer" and "Load `game-director`, then hand over". Without a reviewer, plan your own review. Add "Load `game-qa`, then run the full tests" when the job needs that run. Without such a list, keep the same lines in the working notes. When an item starts and its skill is no longer in view, load it before the first edit or command. After a compaction or handover also reload this skill. A summary keeps decisions but drops instructions.
- Name the skills in each delegated brief. A worker's loaded skill does not reach the lead, who still judges the result.
- Set a stopping point in each brief. Have the requested result handed over once its checks pass, and make optional extras a separate task so that integration and review do not wait. When test edits are in scope, a ban on weakening tests still allows correcting a wait that is too tight, unless the limit is itself a requirement. Say so in the brief.
- Apply each workflow once. Keep one plan, one working game and one verification pass. A host's image, audio or browser skill explains its tool and does not replace the row. If a skill is missing, use the project's tools and report the gap.

## Play, improve and replay

Read [starting and finishing](references/start-and-finish.md) before the first change and again before the handoff. Read the [play record](references/play-record.md) for repeatable checks, failed attempts or a handoff.

1. **Start from play.** Play an existing game before changing it. For a new game, build one representative scene and play it before expanding. Turn each required outcome and protected behavior into a check.
2. **Observe.** Use the actual controls. Compare what the player perceives with the game state. Fix broken actions and lost progress first, then the largest gap in the request.
3. **Change.** Make one small change for one plausible cause. Predict what the player will notice and what would disprove it. Keep a version you can return to.
4. **Replay.** Repeat the same inputs from a comparable state. Then try a variation that could expose a regression, and the next action after it.
5. **Decide.** Keep what the evidence supports. Repair a regression or undo only your own change. Try another cause instead of repeating an unchanged experiment. Respect limits on time, attempts and cost.

Continue until the outcome is demonstrated or a real constraint stops progress. Scale the pass to the request. A passing smoke test cannot establish feel, readability or release readiness.

## Order the work

1. Agree shared rules, data and interfaces. Build each feature to a playable state.
2. Run the existing tests that cover a changed screen, rule or file as soon as the change is in. After changing saved data or stored settings, run the save and progression tests right then. When you delegate tests, name who runs each affected one. The full run at the end is a last check, not the first.
3. Once rules, saved data and measuring tools are settled, start any planned independent review of them. It needs little of the machine and must not wait for a long run.
4. Tune with short runs that each serve one named decision. Before the full verification, resolve reported test problems that could spoil it, such as a wait that barely covers the normal duration. Then run it once.
5. After a later change, repeat only the results that depended on it.

## Finish

- Mark each required outcome PASS, FAIL or NOT RUN on its actual target. Never substitute another runtime or a static preview.
- Compare the result with everything agreed during the job. Name each agreed item that is not done, each review finding left open and each target missed, without waiting for the user to ask. Do the same when one stage of a larger proposal ends.
- Rebuild the file or address the user opens when delivery is in scope. Otherwise say plainly that it is out of date.
- Hand over the playable result, launch steps, controls, observed changes and limitations. Stop when the scope is complete, a user limit is reached or no authorized action can advance it.
