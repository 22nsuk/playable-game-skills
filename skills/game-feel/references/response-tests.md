# Response tests

Choose the probe closest to the complaint. Work from a reproducible state with the same build settings, controls, camera, seed and target for each comparison. Use the project's rules to define expected results. The examples below describe individual games.

## Find the delay

Compare input arrival, the simulation decision, first rendered acknowledgement, contact or resolution and regained control. Use a common monotonic clock for instrumented endpoints. Record tick rate, frame rate, time scale and sampling method. Keep wall time, simulation ticks, render frames and audio playback distinct. Check a slower rendering cadence with the same simulation settings when timing is suspect.

For example, an input reaches the game at 120 ms, the simulation accepts at 132 ms, the renderer submits a wind-up at 146 ms and contact commits at 380 ms. Input to submission took 26 ms. The later hit may be intentional. If nothing communicates acceptance during the wind-up, try an earlier pose before shortening the attack. Submission time excludes display delay. A recording starting after input cannot measure end-to-end latency. Use repeated samples, report the observed range and watch for missed inputs alongside successful timings. Derive the target from the game's cadence and player need.

## Test the boundary

- **Jump.** Separate a press buffered *before landing* from grace *after leaving ground*. Track the press and last valid support separately. For a rule with an inclusive four-tick buffer, try presses three, four and five ticks before landing. The first two should each launch once in separate attempts. The last should expire. Test a held key and a second press in flight. Consume eligibility on takeoff. Preserve the chosen clock and boundary convention when changing frame rate.
- **Retry.** Retry from the floor and in midair, pressing jump immediately after retry before another physics step. If fresh presses should count, retain the new press until spawn contact is confirmed within the intended window. Discard the previous attempt's input, contact and delayed callbacks. Reverse the order to test a press that belongs to the old attempt. Also retry at goal contact and then finish normally.
- **Stick or steering.** At a fixed approach speed release, reverse, then repeat after losing pointer capture or focus. Compare stopping distance, time to reverse velocity, turning radius and camera recovery. Inspect raw intent separately from inertia. A released stick can be neutral while the rider coasts. Reacquire control with a new drag. On mixed devices release one of two held sources and confirm the other still works.
- **Turn or placement.** Preview, reject or cancel, then execute a different legal move. Compare the board, currency, inventory, history and selectable actions at each step. In a route puzzle, try going back through a forbidden tile after a pickup. The boat and item count stay put, the rejection is legible and a legal turn clears it. Try both exits after reset. For open-ended building, return to the placed object and continue another activity.
- **Pending or hybrid action.** For a delayed response distinguish requested, pending, confirmed and refused. Resolve once even if a reply repeats. Test a late response after changing context. When swapping from live play to a menu or tactical phase, verify ownership of the opening input and first input back. Preserve intended background simulation.

## Compose feedback

1. For an attack, compare a miss, block and clean hit. Tie anticipation to intent, contact to the confirmed target and recovery to when the next input is legal. For a collection game compare the penultimate and final pickups on each control path. Check the score changes once, completion appears only when due and the next objective or available action stays legible.
2. Anchor the most important cue near the decision. Keep it readable under repeated contact. Try the smallest silhouette, pose, text or contrast change that separates outcomes. Keep the camera's aim reference stable. Check edge targets, fast turns, overlapping cues and a return to the base pose.
3. If using hitstop, specify which simulation clocks slow and which feedback, UI and input paths continue. Bound repeated holds. Test pause, cancellation and retry during the hold. Clear offsets, audio ducking, queued effects and control locks on exit. Keep cosmetic randomness independent of gameplay.
4. Pair meaningful sound or vibration with another cue. Check onset against contact in an unpaused recording with audio, including dense repeats and interrupted sounds. Respect player settings and missing hardware. An audio dispatch log proves only a request.
5. Try ordinary and reduced motion, including a live change during the effect when supported. Remove nonessential kick, zoom, travel and flashing while preserving essential movement and state. Check the final combined output under repeated events. Avoid flashes when the result cannot be verified. Also check with sound and vibration off together.

## Record a decision

Add a row to the existing play record or give a short observation inline. Include the target, input steps, expected result, comparison versions, observed cue and next action. Attach comparable captures or traces and identify checks that failed or could not run.

Example for a touch game with inertia. Before the fix, a cancelled drag left rightward intent active until a second drag. After the fix, intent returned to neutral on cancellation, the rider coasted to a stop within the original braking distance and a new drag reversed direction. Keep the release fix. If tested only with emulated touch, leave physical-device response unverified.
