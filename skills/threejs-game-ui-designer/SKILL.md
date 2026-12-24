---
name: threejs-game-ui-designer
description: "Design or fix a Three.js game's HUD, menus, dialogue, overlays, text size, safe areas and touch controls on any screen size; not general web UI."
---

# Three.js Game UI Designer

Make game UI intentional, readable, responsive, and specific to the genre.

Resolve `<this-skill-dir>` from the actual loaded skill file; resolve sibling skills beside it before runner-discovered alternatives. Use only accessible resources and runtime tools; report unavailable captures or measurements as unverified, not as passing evidence.

Preserve the user's requested scope and style. For a narrow HUD fix, retain the existing design and check the changed state and target viewports. For a complete UI pass, use the full workflow below. Mobile input is required when mobile is a target, not because a desktop-only game has UI.

## Reference

`references/ui-patterns.md` — hierarchy and required states, HUD zones, menus, touch controls, responsive constraints, style cohesion, state wiring, and access and comfort. Read it before designing HUDs, menus, overlays, touch controls, or responsive layout.

Load `threejs-image-generator` when logos, icons, GUI art, faction marks, menu backgrounds, or 2D HUD assets would raise the quality. `threejs-3d-generator` only for genuine 3D menu objects and diegetic props, not flat HUD elements.

## With a general interface-design skill

Apply any user-selected general interface-design or accessibility skill to the game's DOM surfaces using its applicable criteria and report format. Retain game-specific HUD clearance, state wiring, touch intents, canvas overlay constraints and world cohesion. Use the stricter compatible threshold for equivalent metrics and conditions. Resolve other conflicts against governing requirements, user scope and functional constraints; state routine reversible assumptions and ask before material unresolved choices. The access and comfort checks and narrowly scoped layout exceptions in `references/ui-patterns.md` apply with or without another skill.

## Workflow

1. Capture desktop and mobile screenshots of what exists.
2. Inventory the UI states the design actually has: gameplay, pause, settings, applicable fail/retry or win/milestone, loading, touch controls.
3. Set the hierarchy: survival and status, then objective, then feedback, then flavor.
4. Replace utility stat cards with authored clusters, meters, badges, icons, alerts, and modal states.
5. Use stable dimensions, safe-area padding, text-fit constraints, and hover/pressed/focus/disabled states.
6. Wire UI to game state rather than duplicating game rules inside UI code.
7. Check text fit and overlap with the longest likely values, safe areas, touch targets, and real state changes on the smallest and largest supported views.
8. Check access and comfort: text contrast against real scene backgrounds, keyboard and button activation paths, input isolation, announcements, the live player's motion setting and flash safety per `references/ui-patterns.md`.

## What goes wrong

A generic dashboard of stat cards · UI covering the player, threats, or the next decision · text that shifts and clips on mobile · decorative panels that reduce readability · touch controls that look right but emit no intents.

## Report

UI intent and states covered, files changed, target-viewport screenshots, text-fit and overlap findings, safe-area and touch-target evidence where applicable, access and comfort checks with what was measured, and remaining risks. Feed these results into the lead's consolidated pass rather than rerunning unchanged game-wide checks.
