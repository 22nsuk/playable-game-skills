# Night Ferry

An optional self-contained desktop keyboard puzzle. Copy the starter only for a new project where this example fits. It needs a standard Godot 4 executable and no plugins, imported art, network service or .NET runtime. The engine checks cover Godot 4.0.4 and 4.5.1 with the Compatibility renderer.

## Create and play

Resolve the skill directory from the installed SKILL.md. From the parent of a **new** directory run the following commands.

```sh
python3 <this-skill-dir>/scripts/create_game.py ./night-ferry
godot --path ./night-ferry
```

The creator refuses existing destinations. If Python is unavailable, copy the contents of `assets/night-ferry` from this skill into a fresh directory. Run the copy so editor caches stay outside the installed skill. Open the copied project.godot in the matching editor to extend it.

## Rules and layout

Choose a route through a seven-by-five channel. Collect three lanterns, then dock at the flag. Use arrow keys for one orthogonal move per press. The boat leaves a permanent wake behind it. Edges, reefs, the wake and the locked harbor reject moves without spending a turn. An orange message indicates a blocked move or a dead end. Press R for a fresh voyage at any time. Reaching the harbor ends movement until restart.

The fork at the first lantern offers a northern and a southern route. Leave a lane open for the last lantern and the harbor. A known solution from reset is right twice, up twice, right twice, down four times, right twice, up twice. Mirror the vertical moves for the southern route. The input test completes both routes from reset.

- `project.godot` selects the main scene, logical canvas and renderer.
- `main.tscn` and `main.gd` handle keyboard events and draw the chart. The arrow keys use built-in UI actions in a board with no focusable widgets. Give gameplay its own actions when adding menus or configurable bindings.
- `voyage.gd` owns the grid, move legality, wake, pickups and completion. Extend this model and its tests together. The example intentionally has no timer or save system.
- `tests/check.gd` instantiates the configured main scene and injects key presses and releases through the engine. Adapt the assertions and paths when changing the rules.

## Verify the copy

The commands below use the current profile. Godot stores logs under `user://` by project name, so even a fresh copy can rotate your regular Night Ferry logs. To preserve them, give each Godot process a fresh temporary data directory via `XDG_DATA_HOME` on Linux, `APPDATA` on Windows or `HOME` on macOS. Set it only for that process.

```sh
godot --headless --path ./night-ferry --script res://tests/check.gd
run_dir=$(mktemp -d "$PWD/ferry.XXXXXXXX") &&
  godot --path ./night-ferry --script res://tests/check.gd -- "$run_dir/active.png"
```

The rendered run needs a working display and an unused absolute PNG path with an existing parent. Use a fresh directory for each run. The equivalent PowerShell commands follow.

```powershell
$runDir = New-Item -ItemType Directory -Path (Join-Path $PWD ([guid]::NewGuid().ToString())) -ErrorAction Stop
godot --path ./night-ferry --script res://tests/check.gd -- (Join-Path $runDir.FullName active.png)
```

Optionally append a second new absolute PNG path for the first fork and a third for the rejected backtrack. Compare the fork, rejection and next legal move in that order. The boat stays at the fork through rejection, the count stays at 1/3 and the rejection clears on a successful move. Inspect the actual cue on screen separately. The runner reserves each destination with a sibling directory such as `active.png.lock` while saving. If another run has reserved or written that path, the conflicting run exits with code 2. An interrupted save can leave a lock or incomplete image. Use a fresh directory and keep other runs' files intact.

After the first lantern, a rejected backtrack and the next legal move, the test checks the sail and hull at both the starting and destination cells against the opening frame. Inspect the saved image for the wake, the boat one cell above the first lantern and the 1/3 counter. Update the sample points and color checks if you change the artwork. Both runs require exit 0, the final `PASS Night Ferry` line and no script or engine errors. Apply a timeout in automation. The headless run sends keys directly to the unhandled input stage and covers logic only. The rendered test uses simulated events through the normal engine input path. For desktop input verification also start the ordinary game and use the keyboard through the window.
