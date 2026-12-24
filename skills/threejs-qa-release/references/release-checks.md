# Release Checks

What to check beyond the QA pass in this skill's `SKILL.md`, and the traps that repeatedly ship broken games.

Apply the full list for a release or a complete game. For a narrow change select the affected behavior and shared risks, and reuse the lead's checks from the same code/asset revision. Mobile checks apply when mobile is a supported target. Changes to animated models need the motion pass in `visual-test-harness.md`.

## Mobile

- Touch controls emit game intents, not just visual press states.
- Pointer release, cancel, and blur cannot leave a control stuck down.
- Safe areas respected; touch targets reachable and separated.
- Page scroll does not steal gameplay input.
- Orientation change and resize preserve canvas and HUD. Check short landscape phones as well as portrait. A layout rule based on width alone can give them the portrait layout.
- DPR and frame time acceptable on the mobile tier.
- Desktop input still works unless it was intentionally removed.

## Large displays and first visits

- Open the screens and active play at the largest supported size, such as 2560x1440 with device scale 1 for a desktop game. The inspector's desktop profile is 1280x720, so a larger size needs its own browser run. HUD text, portraits, speech bubbles and banners must be readable at the normal viewing distance there and at the smallest supported size.
- Serve the production build, clear the browser cache and throttle the network. Open each new screen once in play order and watch for textures, portraits or models that pop in. A warm cache or the dev server hides this.

## Access and comfort

- Measure minimum HUD/banner text and state-indicator contrast across reachable composited colors using `threejs-game-ui-designer/references/ui-patterns.md`. Record the minimum, relevant scene/UI states (including intermediate backgrounds), and any justified bounds; do not infer a pass from brightness extremes alone. Retain non-color cues and applicable text scaling/reflow; document narrowly justified play-surface exceptions.
- Verify discoverable bindings and actual input in supported layouts (including wide fine-pointer desktop and narrow/touch where applicable); use real Tab traversal to reach visible controls, not only programmatic focus. Exercise the keyboard ownership contract in `threejs-game-ui-designer/references/ui-patterns.md`: native editing, Enter/Space/click-only activation, visible/restored focus and handover (including custom/composite scopes and nested activation controls), UI-consumed shortcuts, and movement on unclaimed HUD keys. Verify game-owned scroll keys on both page and focused play surface without canceling native button activation. Test modal blocking/resume with held keys, pointer capture and pending activations. Check independent input release on blur, hidden tab, cancellation, capture loss and disposal; verify release even if UI consumes keyup, no re-arming on stale repeats and no duplicate activation from a pointer click.
- Live regions announce discrete events only; changing timers/score ticks stay outside them and identical displayed values do not cause repeated DOM writes.
- Exercise the real player preference (initial and changed system setting, plus an explicit in-game override if implemented) in normal and reduced modes, not just the screenshot hook. Verify gated effects stay comfortable, essential gameplay and cues remain usable, and capture-only stabilization stays separate.
- Apply Motion Comfort in `threejs-gameplay-systems/references/game-feel.md` to overlapping/repeated effects at the largest supported view in both modes. Verify the combined flash rate or both WCAG 2.3.1 thresholds, independent of reduced motion. If necessary evidence is unavailable, record the unverified check; do not claim safety or WCAG conformance from stills or a capture hook.

## Core-loop coverage

Apply the loop cases in `game-qa` against the adopted design. For release-ready gameplay claims, translate those checks into actual browser inputs and observable assertions using the playtest bot reference. Verify the packaged build separately without relying on development hooks.

## Production release

- Test the production build using the project's preview command or compatible runtime, not the dev server. A static file server is sufficient only for fully static output.
- For server-backed output, serve the client and run the built server bundle. Exercise required API and server-rendered paths where applicable. For example, Expo Web may export a server bundle even with `web.output: "static"` when API routes are enabled. Mark required but unexercised paths NOT RUN.
- Verify the base path (such as Vite `base` where applicable), public assets, and any applicable API routing against the intended host configuration.
- Debug GUI, diagnostics overlays, verbose logging, and test shortcuts are gated or removed from the player-facing build.
- Bundle and large assets reviewed.
- No API keys in client code, checked-in files, built assets, or browser-visible environment.
- Deployment command or artifact location, required runtime, and browser support assumptions documented.

## Performance evidence

When draw calls, asset counts, shaders, shadows, or post-processing changed: renderer calls, triangles, geometries, textures; FPS or frame time where available; DPR cap and post/shadow settings; physics engine, timestep, body and collider counts, active sensors, CCD bodies when physics changed. Measure during active gameplay, not the idle view, and compare before/after when performance work was the request. Alternate the two builds as described in `game-qa/references/runtime-evidence.md`. After a changed selection or mode, check that shaders, buffers and textures for it load before play starts.

## Traps

These are the failures that actually reach players:

- Dev server tested, production build shipped untested.
- Static host base path breaks every asset.
- Debug UI visible to players.
- Mobile UI passes a screenshot but the controls do not work.
- Canvas is non-blank but the wrong app is running on that port.
- Physics looks right on screen while collision proxies, sensors, or restart cleanup were never exercised.
- Screenshots are title or idle views rather than active play.
- A capture was labeled with a requested state that its hook never applied, or old inspector reports were reused as current-run evidence.
- A premium claim with no scorecard and no renderer diagnostics.
- A generation API key or a temporary provider URL left in client code.
- An endlessly animated button never counts as stable, so an automated tap times out although players can press it. Check that it is visible and enabled, then send real pointer input to its center.
- A probe that samples once per frame misses screens that open and close between samples. Assert the inputs sent and the final state instead of every intermediate screen.
