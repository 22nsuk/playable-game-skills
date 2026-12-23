# Media checks at delivery

Read the relevant section for the selected asset. Use actual consumer settings and an adjacent working asset as the starting point. Test the smallest important detail in the hardest expected state.

## Sprites, tiles and interface art

- Record the visible extent, canvas, pivot, pixels per world unit or UI scale, alpha convention, filtering and intended backgrounds. Keep text, hit areas and accessible labels independent of decoration.
- For sheets, verify frame names or order, grid, gaps, margins, trimming offsets, durations and loop points against the animation. Example with a 2 px outer margin, four 32 px cells and three 2 px gaps gives a width of 138 px. The last cell starts at x = 104 and ends before x = 136. Check the last frame and the return to the first.
- Keep the foot or grip anchored across trimmed frames. Test a turn and an interrupted animation. Inspect edges on light and dark backgrounds. Check tile adjacency, atlas bleed at distance, nine-slice corners under stretch and UI at the narrowest supported size.

## Surfaces and effects

- List the color and data maps, channel packing, normal convention, UV scale, wrap, mip and compression settings. Confirm the target shader interprets each channel correctly. Distinguish a bad import from lighting by checking a known material under the same light.
- Inspect seams over a repeating surface and at a grazing angle. Check transparent borders, sorting, peak overlaps and reduced effects in motion. Compare decoded residency and overdraw with the target budget. A small download can still occupy substantial memory.

## Models, rigs and animation

- Check units, up and forward axes, origin, root transform, bounds, material slots, external textures, attachments and collision proxies against a known scene object. Round-trip the delivered file with its dependencies. Test mirrored parts and negative scale if present.
- Compare the bind pose, joint mapping, weights and named clips before retargeting a set. Check a planted foot, a weapon socket, loop transition and an interrupted action. Identify whether animation or game code owns root motion so movement is applied once.
- Inspect silhouette at play distance, level changes, shadows and culling through extreme poses. Measure the relevant instance count, draws, skinning and memory with the intended crowd.

## Sound, music and voice

- Identify the listener, event, priority, spatial or UI role, bus and fallback cue. Preserve the editable mix. Check format, sample rate, channels, duration, loop metadata, stream or preload choice and any performer or voice permissions needed for this use.
- Listen to the decoded runtime result. Test first playback, attack timing, tail, loop seam, repeated triggers, voice limits, competing dialogue and music, pause, restart and mute. Avoid doubled events or a click at the join. Keep critical information available with sound off.
- Distinguish a file that decodes, a playback event and sound actually heard. If output cannot be monitored, report that gap. Preserve the user's volume and mute state.
