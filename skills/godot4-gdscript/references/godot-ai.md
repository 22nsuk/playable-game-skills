# Optional Godot AI MCP workflow

Use [Godot AI](https://github.com/hi-godot/godot-ai) when an authorized connection helps inspect the editor, reproduce input or capture a running game. The starters and [CLI tests](verification.md) work without it. Check installed tool schemas and enabled domains. The examples use [v4 tools](https://github.com/hi-godot/godot-ai/blob/v4.6.2/docs/TOOLS.md), exercised with plugin and server 4.6.2 on Godot 4.7.

## Connection and scope

- Prefer the host's existing MCP tools. No connection, unsupported engine, excluded operation or incompatible schema? Use the project CLI or manual play when permitted. If the request specifically requires MCP, report the missing coverage.
- New v4 installs require Godot 4.7 or later in the 4.x series. Preserve older projects. Only for explicit setup work, follow the upstream instructions for uv, the matching add-on and the dock's Clients & Tools panel. Enabling the add-on can change project settings and autoloads. Client configuration can replace entries across scopes. Review intended changes, telemetry preferences and trust before proceeding. Keep credentials out of source and logs. Use the generated authenticated attach command, never a bare HTTP URL.
- Call `session_manage(op="list")`. Compare the full project path, Godot version, editor PID and current scene with the request. If two editors match, resolve which one to use. Never infer the target from an active tab or project name. On containers or remote machines establish the path mapping first.
- Pin the exact `session_id` on every subsequent call. Avoid changing the server-wide active session. Recheck identity after reconnects. Read `editor_state` and, if relevant, `scene_get_hierarchy` for the open scene. A read-only request stops at inspection. Preserve unsaved changes, existing play sessions and user controls.

## Optional local connection probe

When the host cannot enumerate tools and a local bridge is requested, use [probe_editor.py](../scripts/probe_editor.py) from this skill in a Python environment that already includes the matching Godot AI v4 package and FastMCP. An isolated uvx installation need not expose these imports. The probe invokes the official stdio attach bridge with telemetry disabled, which can start a local backend. It issues only session list and pinned editor state reads. It never installs packages, configures clients or starts play.

```sh
python3 scripts/probe_editor.py /path/to/game
python3 scripts/probe_editor.py /path/to/game --session-id '<exact-id>' --port 8642 --ws-port 9500
```

Use the actual port pair from the dock. The probe assumes the default tool domains and a shared local filesystem. Use the configured host for other setups. Exit 0 means the editor answered for that path. A stopped game or an unavailable capture can be a valid response. An absent or ambiguous match, missing dependency or connection failure exits nonzero.

## Authorized playtest

1. Record the starting state and expected main scene. Check existing playback and dirty files. For a new run use `project_run(mode="main", autosave=false, session_id=ID)` or the agreed current/custom scene. The default saves pending edits. Even with autosave disabled, editor and game code can write files. Use a disposable profile and copy for isolation. If already running, the requested scene may not have launched. Never take ownership of someone else's run.
2. Check `current_run_errors`, `recent_errors` and `game_status.status`. Poll `editor_state` with a deadline while launching. Only `live` confirms a working game helper. For `break` inspect the debugger reason. For `no_helper`, `not_live`, `stopped`, timeout or unknown state, withhold input and investigate. `is_playing` alone is insufficient.
3. Verify the live root with `game_manage(op="get_scene_tree", session_id=ID)`. Use `get_node_info` or `get_ui_elements` on the runtime for before/after evidence. Use `input_key` with matching press and release for event handlers. Use `input_sequence` for frame-timed actions polled from Input. An action sequence bypasses key bindings. Release controls you pressed even on failure.
4. For captures require both a live helper and `game_capture_ready=true`. Request `editor_screenshot(source="game", session_id=ID)`. The default editor viewport can show a different scene. Verify returned image content, retain fresh per-run evidence and record simulated input separately from physical controls.
5. Check `logs_read` with both game and editor sources, including the editor's debugger errors via offset pagination. Inspect each response for tool errors. Retain the first failure. Stop only a run you started via `project_manage(op="stop", session_id=ID)`, then verify it stopped. Do not clear logs, quit the user's editor or save scenes during verification.

### Sunskip example

In a disposable running Sunskip project, the following arguments for `game_manage` move the rabbit right for ten frames. Replace ID with the confirmed session. For [grouped tools](https://github.com/hi-godot/godot-ai/blob/v4.6.2/src/godot_ai/tools/_meta_tool.py#L146-L159), keep `op` and `session_id` at the top level and put operation arguments inside `params`. Verify the rabbit changed position and the action was released.

```json
{
  "session_id": "ID",
  "op": "input_sequence",
  "params": {
    "steps": [
      {"at_frame": 0, "action": "move_right", "pressed": true},
      {"at_frame": 10, "action": "move_right", "pressed": false}
    ],
    "settle_frames": 2
  }
}
```

Send separate `input_key` press and release pairs for Space, P and R. Check visible lift, the pause message and restoration of the starting position. For deterministic jump and landing assertions run the example's SceneTree script via CLI. The plugin's [test_run](https://github.com/hi-godot/godot-ai/blob/v4.6.2/docs/testing.md) discovers its own synchronous suites and cannot run these asynchronous scripts directly.
