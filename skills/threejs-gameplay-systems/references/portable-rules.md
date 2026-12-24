# Portable rules

Use this when you replace the scaffold's sample rules, when a game may later run in another engine or on a server, or when you port one. An existing game keeps its own structure unless the user asks for the separation or the port needs it.

## Keep the rules apart

| Part | In the scaffold | On a port |
| --- | --- | --- |
| Numbers and layout | `src/data/relay.json` | Load the same file |
| Rules | `src/rules/relay.ts` | Translate |
| Recorded run | `replays/relay-run.json` | Replay it to compare |
| Host: input, loop, events | `src/game/Game.ts`, `src/core/` | Rewrite with the engine's own tools |
| View, sound, HUD | `src/view/`, `src/systems/` | Rewrite. Models, images and audio can carry over |

- The run is plain data: numbers, booleans, text and lists. It survives being written to JSON and read back.
- One function creates a run. Another advances it by one step from the player's intent and returns events such as "collected".
- The rules import no renderer, page, input device, clock or random source. The host passes the data in.
- The view, sound and HUD read the run and the events. They never change the run.
- Randomness that affects the outcome keeps its generator state inside the run. A port needs the same generator, including its 32-bit integer arithmetic. The scaffold's seeded generator only turns the relays for show.

`npm run test:rules` checks rules, loop and recording without a browser.

## Choose the step

- **Real time.** Every step covers the same time, whatever the display rate. The host adds up real time, runs the steps that fit, drops a long stall and draws between the last two states. Count timers in steps, not in added fractions of a second.
- **Turns and puzzles.** A step is one accepted action. A rejected action leaves the run unchanged and says why. There is no clock to port, and the recording lists actions.
- **Both.** Give each mode its own step and record the handover between them.

A physics engine does not give the same positions in another engine. Keep score, damage and winning in the rules, and compare those outcomes instead of positions.

## Relay as an example

The run holds `x`, `z`, `vx`, `vz`, `collected` (one flag per relay), `score`, `complete` and `elapsedSteps`, all starting at zero or false. The intent is `moveX`, `moveZ` and `dash`. One step does this, in this order, with `dt = 1 / stepsPerSecond`:

1. If the run is not complete, add 1 to `elapsedSteps`. The step that completes the run still counts.
2. If the move is longer than 1, measured as `sqrt(moveX * moveX + moveZ * moveZ)`, scale it to length 1. A shorter move stays shorter.
3. The wanted velocity is the move times `speed`, and times `dashMultiplier` while dashing. Move the velocity towards it by the share `1 - exp(-acceleration * dt)`.
4. Add velocity times `dt` to the position. Limit `x` to `halfWidth - margin` and `z` to `halfDepth - margin` on both sides. The velocity stays as it is at the edge.
5. Go through the relays in list order. Collect each one not yet collected whose distance is at most `playerRadius + relayRadius`: set its flag, add 1 to `score` and report `collected` with its index, counted from 0.
6. When all are collected for the first time, set `complete` and report `completed`.

Movement continues after completion. +x is right, +z is towards the camera and y is up. Godot uses the same axes. Unity needs z negated. In a 2D view with y pointing down, z becomes y.

## The recorded run

- `stepsPerSecond` must equal the value in the data file.
- `inputs` lists `[steps, moveX, moveZ, dash]`: hold that intent for that many steps.
- `expected.events` lists each event with its `step`, `type` and, for a collection, `index`. Steps count from 1 and go on after completion, unlike `elapsedSteps`.
- `expected.checkpoints` gives part of the state after certain steps, `expected.final` the whole run and its last `step`.

Record a run that uses every rule, including an edge, a rejection where the game has one, and the end. Keep it clear of near misses, where a rounding difference would decide.

After an intended change to rules or data, run `npm run record:replay` and read what changed in the file. Never record again to make a failing test or port pass.

## Port in this order

1. Load the data file unchanged.
2. Translate the run and the step. Keep the order of operations and the kind of each comparison.
3. Replay the recording without drawing. Events, steps, counts and flags must match exactly. Positions and velocities may differ by about 0.000001 with 64-bit numbers. Allow about 0.00001 with 32-bit numbers, which many engines use in their vector types. A longer recording can drift further.
4. When it differs, find the first checkpoint that is off and compare step by step from the one before.
5. Connect the real input to the same intent. Check every direction, diagonals and touch.
6. Build view, sound and HUD, then play both versions side by side.

A matching replay covers the rules on that one route. It says nothing about feel, camera, readability or sound, and it can miss a small change to data the route barely touches. Play the port and test its feel as a new target.
