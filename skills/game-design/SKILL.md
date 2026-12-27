---
name: game-design
description: "Design or balance game rules, difficulty, levels, tutorials and story; not code fixes or playtests. Use in any engine before changing win rates, stats, progression or AI strength, for a critique and for the design phase of a build. Leave engine choice to its own workflow."
---

# Game Design

Turn the player experience into decisions, consequences and a way to check them. Use the user's language and requested format.

## Scope and decisions

- For design only, return the requested plan or critique. Write a document if requested. Stop before implementation, scaffolding, asset jobs or playtesting. A design can be made without choosing an engine.
- During an authorized build, give the implementation owner the rules, observable feedback and acceptance criteria below. Continue the build under the existing project workflow. Leave input APIs, simulation, rendering and evidence collection to that workflow.
- Reuse the current brief, rules and adopted decisions. Preserve the latest applicable constraints, numbers, negations and explicit non-goals. Label new proposals and keep deferred decisions open. Ask only about material conflicts or unresolved choices that block dependent work.
- For a critique or one changed mechanic, isolate the affected choice, explain the consequence, propose the smallest useful change and say how to test it. Preserve unrelated systems. Before proposing a new or optional rule, name what players already rely on that it would change, such as how pieces move, what they can predict or when a turn ends. Include what AI opponents would have to learn. Lead with a version that leaves those alone, and mark any that does not. For a port, preserve the source loop and flag any input or presentation adaptations.

## Design first

For a new game or substantial redesign, create or update these three short sections together. Scale them to the request. Use [genre patterns](references/genre-design.md) for the relevant loop, layout, pacing and verification questions.

1. **Design brief.** Name the player promise and intended feeling, primary and secondary verbs, meaningful trade-offs or creative possibilities, constraints, and what changes over a session. State the decision cadence in seconds, turns, actions or player-chosen milestones. Identify the target controls, feedback, progression and non-goals.
2. **Core loop contract.** From a known state, the player uses a verb toward a goal or experience. Specify when the action is legal, what commits once, what changes, how the player notices, and which meaningful choice follows. Include endings and recovery only when designed. Explain how a rejected or cancelled action differs from success.
3. **Level, encounter or board plan.** Sketch the starting state, viewpoints, readable landmarks or affordances, first choice and its consequence. Show how space or available information changes the decision. Describe how later layouts, waves, combinations or optional milestones build on it. Identify what can vary and what must stay readable.

## Make the loop testable

Map each important rule to a starting state, actual player input, expected state or world change, visible or audible cue, and next action. State a check that would disprove the design assumption. Separate planned checks from observed results.

- **Real-time pressure.** Establish the first meaningful response, threat, reward and recovery windows. For pressure-driven games, test pressure in the first playable minute, a reason to take a risk, and the designed failure and retry paths.
- **Discrete decisions.** Specify preview, legality, cost and resolution order. Include invalid input, duplicate commits, idle behavior and continuation. Use the discrete-action checks in the genre reference where applicable.
- **Open-ended play.** Demonstrate a lasting or meaningful change and another available activity. Respect the game's own clock. Avoid invented timers, scores, defeat or escalation.
- **Hybrids.** Check each cadence and the transition between them. Specify what persists, what pauses and when control returns.

Design feedback around the primary verb. Give immediate acknowledgement, make anticipation and commitment distinguishable, align contact with its cues, and keep the next decision readable during recovery. Preserve essential signals with reduced motion or muted audio. Identify a tuning variable and the player behavior that would justify changing it.

**Example proposal.** On an untimed garden board, preview a bridge across a stream. A valid placement spends one of two planks and opens a planting site on the far bank. Highlight the new site so the player can plant there next. Cancelling or clicking occupied water leaves both planks and reachability unchanged. If both banks were already reachable, the bridge offered no route choice. Revise the layout before adding more pieces.

## Tune, teach and tell

- **Difficulty and balance.** Read [balance tuning](references/balance-tuning.md) before changing win rates, stats, costs, AI strength, progression or how often something happens. Turn the request into a target first. Prove that the bot or simulation can see the change, compare with the version players have now and keep the target fixed when a result misses it. Aim content behind a gate at the players who passed the gate. A bot can rank versions. Players decide whether the challenge is right.
- **Toning down something special.** A rival match, boss phase, rare item, bonus stage or extra action is there to feel different. When asked to weaken it, first name the difference from ordinary play that must remain and that players can notice. Show the user the current, proposed and ordinary play together, with numbers where they exist. A target close to ordinary removes the feature under another name. If only removal meets a target you chose yourself, correct the target, say so and keep the difference. If the user set or approved the number, do not put a value outside it into the game. When the user named the setting itself, such as a multiplier or its limit, apply it and say that players may not notice what remains. When the user approved an outcome that only removal meets, leave the setting as it is until the user decides. In both cases test the nearest value that keeps the difference as a separate candidate and offer it beside removal and a new target. Continue with independent work meanwhile.
- **Scores, records and endless modes.** Look for a cheap way to keep scoring. Repeat the safest action, stay in the most favorable place and fail on purpose to reset the difficulty. If the score climbs without the intended skill, treat it as a rule defect. Propose the fix, and make it when changes are in scope.
- **Tutorials and story.** Read [tutorials and story](references/tutorials-and-story.md) when players must learn an action, when scenes, dialogue or characters will grow over time, or when players hear the same hints, barks or quest text again. Advance lessons on demonstrated actions. Keep story content separate from code and give missing content a presentable fallback.
- **Screens before every round.** When players pass a loadout, line-up, difficulty or briefing screen each time, remember the last choice and offer a direct start. Keep the full choice one step away.

**Next in a larger job.** Before adding or retiming an action, load the game-feel skill. Before measuring or reporting that a change works, load the game-qa skill. Do this only when the job continues there, the skill is available and it is not already in view. A design-only request ends here.
