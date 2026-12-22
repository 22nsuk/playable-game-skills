---
name: godot4-gdscript
description: "Build, extend, debug and test games in Godot 4.x with GDScript. Use for scene trees, controls, 2D or 3D gameplay, InputMap, physics and Godot-specific verification. Preserve existing versions and languages. Excludes Godot 3, C# implementation and automatic engine migrations."
---

# Godot 4 GDScript

Keep the requested game, engine version, language, platform and scope. Use the project's own entry points and tools. Use this skill independently or after the shared design and QA guidance.

## Confirm the target

1. Identify the intended project directory containing `project.godot`. Check repository instructions, pinned executable or CI, configured features, main scene, attached scripts, autoloads, input actions, renderer, addons and export presets as relevant. A nearby sample, the project file format number or an installed editor alone cannot determine the requested engine version or language.
2. Check the selected executable with `godot --version` and its own `--help`. Substitute the actual executable path throughout. Use the pinned 4.x release when one is specified. Avoid opening a project in an incompatible editor. Resolve conflicting versions or ambiguous game roots before running a tool that might rewrite them.
3. In mixed-language projects, keep existing script boundaries. Use this workflow for the confirmed GDScript portion. Follow the project's workflow for C#, other languages and version migrations. Preserve local changes, UIDs, import settings, project configuration and saves.

## Select the work

- **Design or advice only.** Provide the requested answer and stop. For an existing design, carry the adopted loop, inputs, expected feedback, level layout and applicable outcomes into implementation and tests.
- **Focused edit.** Trace the active scene instance from input through the authoritative state to the feedback. Change that path and the affected tests. Avoid recreating the scene, changing renderer or reorganizing unrelated nodes.
- **New game or separate port.** Establish the brief, loop contract and first encounter or board before growing content. For a port, keep the source intact. Use a project that fits the requested genre and dimensions. For a new desktop 2D puzzle or a runnable example, see [Night Ferry](references/night-ferry.md). Never install the sample over a user's game.
- **Playtest, evidence review or verification only.** Use [verification](references/verification.md) for the requested checks. Report observations and blockers. Avoid repairs, scaffolding, source changes, publication and unrequested export work.

## Implement the playable loop

- Keep independently reusable scenes small. Let the owner of a rule commit each action once. Have UI and effects react to committed changes via signals or a read-only view. Use resources for shared configuration and separate per-instance state for health, inventory and cooldowns. Handle the initial state and reset as well as subsequent signals.
- Declare gameplay actions in InputMap and respect remapping. Use unhandled events for discrete world actions after UI processing, filter key echoes and avoid processing a second copy via polling. Sample held movement in physics ticks. Test UI focus, pause, cancellation and release. Use Control anchors and containers for the actual target sizes. Add touch or controller paths when requested.
- For physics-driven characters use the appropriate CharacterBody2D or CharacterBody3D, update velocity in units per second in `_physics_process` and call `move_and_slide()` once per tick. Apply delta to acceleration. Inspect collision shapes, layers and masks. Use Area2D or Area3D for triggers. Check camera framing, lighting and depth on the target renderer for 3D.
- Match the project's typing and lifecycle conventions. Resolve node paths against the instantiated scene. Wait for readiness before reading children. Avoid duplicate signal connections or retained timers on restart. Keep imported assets and their references synchronized. Check the matching minor version's API before introducing newer nodes or features.

## Verify and hand off

Use [verification](references/verification.md) for commands, runtime boundaries and the evidence handoff. Report the game root, exact Godot version, launch command, controls, changed behavior, observed transitions and remaining risks. For narrow work report the relevant subset. Keep headless logic, rendered development play and exported releases separate. If a target is unavailable, give the next command or manual step and mark the missing check NOT RUN.
