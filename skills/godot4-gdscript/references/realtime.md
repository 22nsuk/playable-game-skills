# Real-time movement and traversal

Start with the existing player, active camera, InputMap, physics tick rate and collision layers. Preserve the project's control scheme. The examples below are optional desktop keyboard games. A top-down game, vehicle or free camera needs its own movement model.

## Shared simulation

1. Identify the input that drives motion, its legal window and the cue for success or rejection. Map actions in the project. Poll held axes in `_physics_process`. Latch a discrete press once via unhandled input when UI gets priority. Ignore echoes, release held controls after tests and clear pending jumps on pause, defeat and retry. Check focus loss while moving.
2. Give movement one owner. Set a CharacterBody's velocity in units per second, integrate acceleration with delta and call `move_and_slide()` once per physics tick. It handles the step duration. Keep natural deceleration, knockback or moving-platform velocity where the game needs them. Drive animation from actual travel and contact.
3. Check grounded state from the last move. After a teleport, that result still belongs to the old position. Both starters retain a jump pressed immediately after retry until a physics move confirms the spawn floor. Test retry and jump in the same tick from both the ground and midair. For jump buffering and coyote time, track press and last-grounded windows in seconds, consume both on takeoff and test just inside and outside each boundary. Separate the fall limit from the landing plane.
4. Match static shapes to visible walkable surfaces. Give sensors a mask that includes the player layer and filter contacts by body. Commit pickup or completion once and handle contact on the pause tick. Both cached overlaps and pending area signals can outlive a teleport. For a stationary goal, the examples query the player's current collision shape against the goal area during physics processing. Test retry on arrival, then finish again.
5. Make pause ownership explicit. For a whole tree pause keep the resume UI processing. A movement-only gate is sufficient only if all relevant enemies, timers and interactions respect it. Restore position, velocity, contact state, animation and camera together before accepting the next attempt.

## Compare control response

Trace a discrete press in `_unhandled_input`, its decision in `_physics_process`, the resulting pose after `move_and_slide()` and a rendered frame after `RenderingServer.frame_post_draw`. Compare physics ticks separately from render frames. A tick count alone cannot establish when the player saw a change.

- Before changing speed, try a turn with the camera fixed. Compare the body's velocity, sprite or mesh facing and camera catch-up. Keep jump reach and landing points intact when tuning only presentation.
- Compare retry then jump in the same tick with jump then retry. The starters keep only the fresh press. At a goal, verify that a retry clears completion feedback as well as position. Test a new crossing.
- Trigger a short cue from a state transition or a signal once. Reset active tweens, audio and offsets along with the attempt. Give a reduced-motion player a stable pose, marker or label that still communicates contact.

## 2D

Use pixels and positive Y down. For side views, set horizontal velocity from `Input.get_axis`, apply positive gravity and jump with negative Y. Estimate the time to the apex as jump speed divided by gravity, then test approach speed and landing width in-engine. Reject air jumps unless designed. For top-down movement use `Input.get_vector` with floating motion mode and no platform gravity. Check diagonal speed, corners and sliding.

Keep the character readable against the ground. For scrolling scenes, test Camera2D limits, smoothing on respawn and a look-ahead reversal. Put screen text in a CanvasLayer when the camera moves. When sampling the viewport image, apply the item's canvas transform and account for the texture's pixel scale. Window bars may lie outside the texture.

## 3D

Use metres, positive Y up and forward along negative Z. Keep a simple upright collider. Turn the visual child independently when orientation should not change collision. Check slopes, steps, floor snapping, falling and the shape at spawn. For a fixed aligned camera, map the horizontal and vertical input axes onto X and Z.

For a rotating third-person camera, use a yaw-only pivot above the character. Pitch the camera on a separate child, constrain pitch and keep the pivot unscaled. Preserve analog magnitude. For example, in the physics step of a grounded character:

```gdscript
var stick := Input.get_vector("left", "right", "forward", "back")
var direction := yaw_pivot.global_transform.basis * Vector3(stick.x, 0.0, stick.y)
velocity.x = direction.x * speed
velocity.z = direction.z * speed
velocity.y -= gravity * delta
move_and_slide()
```

Exclude the player collider from a SpringArm3D obstruction check. Test walls, tight turns, overhead cover and respawn. For mouse look handle capture, Escape and recapture. Check depth through silhouettes, lighting and landing cues even with shadows disabled. Use the project's renderer on the actual target.

## Runnable examples

Use a **new** directory for each. Run one of these from the installed skill directory. Omitting the template still creates the [Night Ferry puzzle](night-ferry.md).

```sh
python3 scripts/create_game.py --template realtime-2d ../sunskip
python3 scripts/create_game.py --template realtime-3d ../foxglove
```

| Template | Decision and layout | Keyboard |
| --- | --- | --- |
| [Sunskip](../assets/realtime-2d/main.gd) | Time three jumps across ledges of different heights. Take off near each edge while carrying speed toward the sun flag. | A/D or left/right arrows, Space to jump |
| [Foxglove Isles](../assets/realtime-3d/main.gd) | Land on the middle island before steering into depth toward the golden sun. Jump right with D, then diagonally with W+D. | WASD, Space to jump |

Both games use P to pause or resume and R to restart. Falling ends the attempt. The games need no plugins or imported art. Adapt the level, input and assertions together when changing them.

## Verify

Run from the chosen game directory using a matching executable and an [isolated test profile](verification.md). Bound automated runs with a process timeout.

```sh
godot --headless --path . --script res://tests/check.gd
godot --path . --script res://tests/check.gd
godot --path .
```

- Require exit 0, no engine or script errors and the matching `PASS realtime-2d` or `PASS realtime-3d` marker for each scripted run. Check held movement, pause and resume, a fall, retry, jump and rejected midair jump, landing, goal and replay. Earlier headless versions route discrete presses directly to unhandled input.
- The display run uses synthetic key events and samples the character at its old and new positions. It writes no screenshots. For motion claims retain an unpaused sequence covering takeoff, landing and subsequent control. Compare camera framing and input response during a resize.
- The last command starts ordinary play. Exercise the actual target controls and verify release after focus changes. For an editor session see [optional MCP checks](godot-ai.md). Test an exported build separately.
