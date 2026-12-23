---
name: godot4-gdscript
description: "Build, extend, debug and test Godot 4.x GDScript games. Use for scene trees, real-time 2D and 3D gameplay, InputMap, character physics, cameras, Godot verification and optional Godot AI MCP editor workflows. Preserve existing versions and languages. Excludes Godot 3, C# implementation and automatic engine migrations."
---

# Godot 4 GDScript

Keep the requested game, engine version, language, platform and scope. Use the project's own entry points and tools. This skill works independently. When a shared director is active, use its existing plan and contribute Godot implementation and evidence to the same pass.

## Confirm the target

1. Identify the intended project directory containing `project.godot`. Check repository instructions, pinned executable or CI, configured features, main scene, attached scripts, autoloads, input actions, renderer, addons and export presets as relevant. A nearby sample, the project file format number or an installed editor alone cannot determine the requested engine version or language.
2. Check the selected executable with `godot --version` and its own `--help`. Substitute the actual executable path throughout. Use the pinned 4.x release when one is specified. Avoid opening a project in an incompatible editor. Resolve conflicting versions or ambiguous game roots before running a tool that might rewrite them.
3. In mixed-language projects, keep existing script boundaries. Use this workflow for the confirmed GDScript portion. Follow the project's workflow for C#, other languages and version migrations. Preserve local changes, UIDs, import settings, project configuration and saves.
4. For an explicitly requested or available, authorized editor connection, follow [Godot AI MCP](references/godot-ai.md) before calling tools. Pin the intended session. The CLI works independently. Never install a plugin, reconfigure clients or change the engine version as a prerequisite for ordinary gameplay work.

## Select the work

- **Design or advice only.** Provide the requested answer and stop. For an existing design, carry the adopted loop, inputs, expected feedback, level layout and applicable outcomes into implementation and tests.
- **Focused edit.** Trace the active scene instance from input through the authoritative state to the feedback. Change that path and the affected tests. Avoid recreating the scene, changing renderer or reorganizing unrelated nodes.
- **Whole-game work.** Play the existing scene or first playable version before expanding it. After each improvement replay the original input and a variation, such as a different route or a restart during contact. Preserve working mechanics and verify the requested export separately.
- **New game or separate port.** Establish the brief, loop contract and first encounter or board before growing content. For a port, keep the source intact. Choose a starting point by genre and perspective. See [Night Ferry](references/night-ferry.md) for a discrete puzzle or [real-time 2D and 3D](references/realtime.md) for movement and traversal. Use examples only in a new directory when they fit.
- **Playtest, evidence review or verification only.** Use [verification](references/verification.md) for the requested checks. Report observations and blockers. Avoid repairs, scaffolding, source changes, publication and unrequested export work.

## Implement the playable loop

For continuous input, jumping, camera-relative control or collision work, load the relevant dimension in [real-time gameplay](references/realtime.md). Apply the movement and verification guidance to the active project even when no starter is appropriate.

- Keep independently reusable scenes small. Let the owner of a rule commit each action once. Have UI and effects react to committed changes via signals or a read-only view. Use resources for shared configuration and separate per-instance state for health, inventory and cooldowns. Handle the initial state and reset as well as subsequent signals.
- Declare gameplay actions in InputMap and respect remapping. Use unhandled events for discrete world actions after UI processing, filter key echoes and avoid processing a second copy via polling. Sample held movement in physics ticks. Test UI focus, pause, cancellation and release. Use Control anchors and containers for the actual target sizes. Add touch or controller paths when requested.
- For physics-driven characters use the appropriate CharacterBody2D or CharacterBody3D, update velocity in units per second in `_physics_process` and call `move_and_slide()` once per tick. Apply delta to acceleration. Inspect collision shapes, layers and masks. Use Area2D or Area3D for triggers. Check camera framing, lighting and depth on the target renderer for 3D.
- Match the project's typing and lifecycle conventions. Resolve node paths against the instantiated scene. Wait for readiness before reading children. Avoid duplicate signal connections or retained timers on restart. Keep imported assets and their references synchronized. Check the matching minor version's API before introducing newer nodes or features.

For asset imports, use the project's source files and import settings. Keep the active scene's resource references and required sidecars intact. Avoid editing generated cache files. Test a clean import in a disposable copy, then trigger the asset in the scene. For export work check inclusion and path case on the actual target. Track source and credits in the shared production record when present.

For art direction, apply the adopted palette and shape distinctions in the active scene. In 2D check sprite scale, filtering, draw order and Control overlays at the actual window stretch. In 3D check silhouettes, materials and lighting through the gameplay camera with effects enabled. Inspect the next choice in a second view or state. Keep visual changes separate from collision shapes and game state.

## Verify and hand off

Use [verification](references/verification.md) for commands, runtime boundaries and the evidence handoff. Report the game root, exact Godot version, launch command, controls, changed behavior, observed transitions and remaining risks. For narrow work report the relevant subset. Keep headless logic, rendered development play and exported releases separate. If a target is unavailable, give the next command or manual step and mark the missing check NOT RUN.
