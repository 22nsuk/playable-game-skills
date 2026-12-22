# Verify a Godot project

## Inspect before launching

Use existing project instructions, the matching binary and the requested target. Identify whether the task permits writing imports, local settings or builds. Work in a disposable copy when isolation is needed. Review editor plugins and tool scripts before running an unfamiliar project. Confirm that the expected scene is ready, the game has focus and the player can act. A launched process alone proves little.

```sh
godot --version
godot --help
godot --path ./game
```

Use a project root containing project.godot. When the project requires imported resources and the selected binary supports it, run `godot --headless --path ./game --import` on an authorized working copy. This can create caches and update files. Avoid silently upgrading a project. Use the matching [Godot command-line documentation](https://docs.godotengine.org/en/4.5/tutorials/editor/command_line_tutorial.html) and installed help for flags.

## Choose the smallest applicable pass

| Claim | Procedure and evidence |
| --- | --- |
| Script parses | For a standalone script use `godot --headless --path ./game --script res://path/to/file.gd --check-only`. Resolve missing dependencies or imports before interpreting errors. This covers parsing only. |
| Logic or simulation | Use the existing test command. For a project-provided SceneTree test runner use `godot --headless --path ./game --script res://tests/runner.gd` with the actual runner path. Require assertions, a success marker and clean logs. Bound execution time. Record seed and state changes. |
| Rendered desktop play | Run the intended main scene in a graphical session. Exercise real controls through the window. Capture active gameplay, inspect the image and keep logs through the last action. A rendered virtual display can cover input and pixels. State any emulation or software rendering limits. |
| Motion | Record a moving sequence at normal simulation speed. Check transitions, collisions, camera and feedback timing. A still alone cannot verify motion. |
| Export or release | Check version-matched templates and an existing export preset. Only for an authorized build, use `godot --headless --path ./game --export-release "Preset Name" /absolute/new/output` with the correct platform filename and a prepared directory. Test the actual output separately. Keep signing material private and avoid publication. |

Project copies with the same name can share `user://` saves and rotating logs. Use an isolated profile for automated or destructive tests. Give each Godot child process a fresh temporary data directory via `XDG_DATA_HOME` on Linux, `APPDATA` on Windows or `HOME` on macOS. Keep the parent environment intact. Verify a successful action, rejected or cancelled input, subsequent action, applicable failure, retry and continuity against the design. Inspect for runtime errors even on exit 0. Preserve the original failing observation. Stop any test processes you started.

For automated input, [Input.parse_input_event](https://docs.godotengine.org/en/4.5/classes/class_input.html#class-input-method-parse-input-event) sends simulated events through the engine. Distinguish that from physical device or OS input. For in-engine captures wait for [frame_post_draw](https://docs.godotengine.org/en/4.5/classes/class_renderingserver.html#class-renderingserver-signal-frame-post-draw) before reading the viewport texture. Never infer visual quality from a headless test. If an optional editor integration is available, check whether it saves files before launch and wait for live scene and capture readiness. Use the CLI or manual checks when no integration is available.

For held controls and camera movement, use the [real-time checks](realtime.md). For editor input and game capture, use [Godot AI MCP](godot-ai.md) only when available and authorized.

## Evidence handoff

For each check record the run and revision, exact binary, scene or package, target, development or release build, command, expected behavior, actual input, observations, log and relevant media. Report PASS, FAIL or NOT RUN separately. For structured QA use the shared plan when available.

- Use headless / logic for the non-rendering test and desktop / play for an interactive desktop run. Retain a log and an active-play PNG for play. Record the input method and actual control sequence. Use a separate motion entry for a clip.
- For web exports serve the exported files with the project's required hosting headers. Verify the exact browser URL, startup, input, scaling and errors. Keep this separate from a desktop launch.
- Distinguish simulator or emulator from a physical device. Exercise touch, focus, interruption and resume on the requested target. Record OS, device profile, build and observed limitations.

If only a development scene ran, mark required export checks NOT RUN. If the engine, templates or target are unavailable, identify the missing prerequisite and continue independent checks.
