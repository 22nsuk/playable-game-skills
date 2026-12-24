# Tutorials and story

Use the part that matches the request. Keep both optional for players who want to start playing.

## Teach by doing

1. **Choose the lessons.** List what a newcomer must be able to do in the first real session. Give each lesson one decision and order them by what they depend on. Leave rare details to a help page.
2. **Show the goal.** Name the control for the active device, the remaining count and the cue for success. Update the prompt when the player changes device.
3. **Clear the stage.** Remove random events, loss, clocks and helpers that would do the task for the player. Keep the real rules, timing and input path. If practice must differ, say how.
4. **Advance on the action.** Reading time or a button labeled "Next" does not show that the player can do it. Offer an immediate retry without cost. Let players skip a lesson, leave at any time and return from a menu.

Test each lesson with human-like delays, then with early, late, repeated and wrong input. Confirm that it cannot stall when the player stands still or loses the needed object. The instructions must leave the action visible at the smallest supported size.

Leave a lesson midway and start an ordinary game. Compare the HUD, camera, controls, difficulty and saves with a session that never opened the tutorial. Store only the progress the design calls for.

For puzzle, turn-based or relaxed games, use the same structure with a legal move, a rejected move and a visible change. No clock is needed.

## Make the story easy to extend

- **Keep content as data.** Store speaker, text, picture and trigger outside the scene code. Group entries by the unit that will grow, such as a chapter, faction or character. When several entries fit, choose the most specific one by a stated rule.
- **Plan for gaps.** Supply general lines and a presentable placeholder for missing text, portraits or scenes. Decide which moments deserve authored content and which can be assembled.
- **Check every route.** Verify that each reachable combination resolves, every referenced picture and speaker exists and the longest line fits. Check that a validator accepts the fallback the game itself supports.
- **Count repeats.** A route check confirms that some line exists. It does not notice the same line every time. For each mode or route, list what one full playthrough says in each slot, such as opening, reply, closing, reaction, hint or bark. Count the repeats and look closely at first and last lines. Decide how many are acceptable, since a greeting may repeat on purpose. Give a new mode its own pool for the slots it repeats. Do the same for barks, quest text and hints outside story scenes.
- **Read linked lines together.** When a line answers, quotes or recalls another, read both in the order the player meets them. Confirm that the earlier line is reachable on that route and says what the later one claims, unless the discrepancy is intentional.
- **Prove the extension.** In a disposable copy, add one new entry with only the required fields. Play or resolve all of its scenes. Fix hidden lists that still name the original cast.

Let the player finish the text, move on or skip the whole scene. Do not replay it automatically after a retry. Load the next picture before turning the page. Keep the meaning available without sound, motion or color alone.

Check names, numbers, relationships and order against the game's own state. Avoid revealing later opponents or outcomes on menus unless the design intends it. When working from a reference, take its pacing, framing or structure. Create original characters, dialogue, artwork and music unless the user holds the necessary rights.

## Accept the result

Record the first and last lesson, one interrupted lesson, a full scene, a skipped scene, a missing-content case, the repeat count per route and the return to normal play. Include each supported input and the narrowest layout. A list of files or a passing content check cannot show that a newcomer understood it. Report player observations separately.
