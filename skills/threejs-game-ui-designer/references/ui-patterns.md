# Game UI Patterns

Build the game interface, not a web dashboard.

## Hierarchy and states

Order: survival/status → objective/progress → immediate feedback → flavor. Reach for meters, icons, reticles, badges, alert strips, cooldown rings, inventory slots, minimaps, diegetic labels, and compact clusters before generic stat cards. UI stays outside the play path and clear of threats, pickups, the player, and the next decision, and it carries the world's art direction through material cues, color roles, icon shapes, and motion.

Inventory the states before designing: gameplay HUD, pause/resume, settings (audio/accessibility) when useful, fail/retry, win or milestone, loading/empty/error when assets load async, touch controls when mobile is in scope, and debug UI gated separately. A premium game has more than one HUD state.

Where an icon, affordance, or direct interaction can carry the meaning, use it instead of text explaining an obvious control.

## HUD composition

Zones: top-left for objective, wave, distance, timer, route · top-right for score, currency, combo, inventory, pause · bottom corners for touch movement and action controls · center-top or near-player for short event banners, combos, warnings · near-world for diegetic prompts, target markers, offscreen indicators.

- Fixed-width numeric containers for score, timer, ammo, speed, health, best — values that change width shift layout mid-play.
- Icons plus short labels for unfamiliar resources; meter fills for quantities read at a glance.
- Consistent alert colors across danger, reward, shield, boost, objective, disabled.
- Brief state animation: count-up, meter fill, pulse, slide, snap, ring cooldown.
- Never stack multiple large banners over the play path.

## Menus and overlays

Primary action first (resume, retry, continue, next), then secondary (settings, quit, restart, level select). Restrained panels with meaningful geometry, borders, ticks, glow accents, and material cues — not nested cards or a marketing hero layout inside a game. Icon buttons for pause, sound, restart, fullscreen, settings. Focus, hover, pressed, and disabled states on everything interactive. Debug panels sit behind a dev flag or query param.

Request the next screen's pictures and models while the current screen is showing, or hold a finished placeholder of the same size. Nothing should pop in on a first visit.

## Touch controls

- Pointer events, emitting the same game intents as keyboard and mouse.
- Handle `pointerup`, `pointercancel`, `lostpointercapture`, blur, and visibility change — a missed cancel leaves a control stuck down.
- Safe-area insets; touch targets around 44 CSS pixels; adjacent controls separated enough to prevent mispresses.
- `touch-action` scoped to control regions and the game surface, so page scroll cannot steal input.
- Controls clear of HUD warnings and the play path.

## Responsive constraints

Stable dimensions from CSS variables, `clamp`, grid tracks, fixed icon slots, and fixed-width numerals. Text and portraits stay readable from the smallest to the largest supported view, including speech bubbles, banners and other short-lived text. A fixed pixel size or a cap chosen on a laptop can be too small on a large monitor. Where scaling is needed, combine a `rem` base with a share of the view's shorter side and set the `clamp` maximum on the largest supported display. Don't scale text purely with viewport width, and avoid negative letter spacing. Check the supported views among large display (such as 2560x1440), laptop, narrow tablet, and phone, using the longest likely values — high score, long labels, multi-digit timers. Nothing clipped, overlapping, unreadably small, or shifting as values change; menus stay reachable on every viewport.

## Style and cohesion

Match the genre: arcade racers need speed and status readability, fighters need health/round/impact hierarchy, exploration needs inventory and objective clarity. A limited status palette over neutral surfaces. Connect UI motifs to world decals, faction marks, vehicle panels, pickups, and hazards. One-note purple/blue gradient UI needs a reason from the game world. Unless the art direction calls for them, also avoid these web-page defaults, which read as generic in a game: cream or off-white panels, italic accent words in titles, numbered "01/02/03" section labels, monospace text labels (tabular numerals for changing values are still right), and pill-shaped buttons. After the first pass, check which default styles crept in and replace them with motifs from the world.

## Generated 2D assets

`threejs-image-generator` covers what hand-coded CSS and icons cannot: faction logos, team crests, title marks; pickup/ability/weapon/inventory/achievement/objective icons; hazard signs, decals, lane glyphs, cockpit labels, item badges; menu, loading, and background plates; GUI material references such as glass panels, metal frames, holographic strips, parchment, tactical screens.

`threejs-3d-generator` is for UI that needs a real 3D object — rotating character preview, vehicle garage, weapon inspect, trophy, diorama, diegetic menu prop.

## State wiring

UI reads from a single source of truth and dispatches intents rather than mutating simulation internals. It updates on pause, restart, resize, orientation, mute, fail/win, score, health, boost, combo, inventory, and accessibility changes — with no stale values after a restart.

## Access and comfort

Apply these game-specific checks alongside any applicable general interface checks.

- **Text over the scene.** Judge the minimum contrast across reachable composited foreground/background color pairs at the text location, accounting for opacity, scrims, blur, lighting, effects and UI state changes. Bright sky, explosions, snow and darkness are useful probes, not sufficient bounds: `#767676` text passes against black and white but has 1:1 contrast against the same gray. Include intermediate backgrounds near the text luminance. Meet [WCAG 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html): at least 4.5:1 for normal text and 3:1 for large text (24 CSS px and up, or 18.66 CSS px and up when bold), without rounding up. Use a solid backing or a verified scrim/outline when needed to bound contrast across changing scenes. Sample representative reachable states and justify the bound; untested backgrounds without a defensible bound do not establish a pass. State-bearing meter fills, cooldown rings and control outlines need 3:1 against relevant adjacent colors under the same compositing conditions.
- **Not color alone.** Danger, reward, team, and disabled states also differ by icon, shape, label, or position.
- **Discoverable controls.** Expose essential current bindings through visible, accessible instructions or reachable controls/help. Hiding an input-specific control cluster must not hide the only instructions for an available binding. Keep shortcut descriptions outside live regions and aligned with actual bindings.
- **Keyboard path.** Make applicable menus, pause, settings and ending screens keyboard-operable with visible focus, expected pause/dismissal shortcuts, native Enter/Space or click-only activation and modal focus entry/restoration. Route keyboard input by ownership, not by forcibly blurring controls. A dialog or full UI keyboard scope takes priority over activation-only controls; ordinary HUD buttons, links and toggles outside such scopes retain unclaimed movement and Shift. Native editing/value controls and composite navigation widgets own their keys. An always-on HUD group given a composite role (toolbar, radiogroup, tablist, listbox) therefore suspends keyboard movement while one of its controls keeps focus, including after a mouse click; use plain buttons there unless arrow-key navigation inside the group is intended. Honor shortcuts consumed by UI before the game listener, including `preventDefault()`; the game suppresses scrolling only for accepted gameplay keys, not through an independent blanket listener. Release held keys when ownership changes and on keyup even if UI stops propagation; repeats must not resurrect cleared holds. Preserve independent pointer holds during nonblocking focus handover. Hold controls need meaningful non-pointer activation without a second action from the pointer gesture's click.
- **Explicit ownership in the scaffold.** Mark a custom keyboard-owning region with `data-game-keys="ui"` before moving focus into it (for example, inventory navigation or the debug panel); the entire event path is checked, so a nested HUD/Dash button cannot override it. This scope reserves global keyboard shortcuts; it does not disable explicit actions or pointers. Before opening a blocking context (modal, pause menu), call `InputController.setEnabled(false)` to release held/pending input and capture; restore `true` only when play is active again. Keep mode ownership in the game's UI/state controller, including nested overlays. Do not infer a global input block from focus alone. If ownership changes without focus moving, transition through the blocking context or move focus into the owning scope. Handle custom widget keys before the game's bubbling listener. Remove or narrow older page-wide scroll-prevention handlers; already-canceled events are not game input. Global gameplay bindings leave Ctrl, Alt and Meta combinations to the browser and OS; using those modifiers as bindings requires changing this rule in `InputController`. Ctrl/Alt repeats retain existing holds without starting new ones. Capture-phase observation of either Meta transition or a Meta-modified event releases all held keyboard inputs, even when UI stops propagation or macOS omits other keyup events. Stale repeats cannot re-arm them; independent pointer holds and accepted button pulses remain intact.
- **Announcements.** Use a live region only for discrete events such as a changed objective or a failed run. Keep values that change every frame or second — timers, score ticks, speed — out of it, and write a value to the DOM only when it changes. Give icon-only controls an accessible name, and never hide a container from assistive technology while it holds a focusable control.
- **Motion and flashes.** Apply the player-facing motion policy and independent composited flash-safety limit in `threejs-gameplay-systems/references/game-feel.md` (Motion Comfort). Test the live preference rather than only the capture hook; preserve readable state cues when motion is reduced.
- **Play view and document checks.** A fixed two-dimensional play surface may need a narrowly scoped reflow exception ([WCAG 1.4.10](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)); verify it at target viewports and document why the specific part requires that layout. HUD text and controls, menus, settings, dialogs, and long text still get applicable text scaling, reflow and interaction checks. Do not exempt the entire interface because it overlays a canvas.

## WebGL & Chromium Overlay Traps

- **Pointer-event pass-through:** Give nonmodal HUD wrapper containers `pointer-events: none` and opt in with `pointer-events: auto` on interactive controls so empty margins do not swallow canvas input. Modal overlays instead block underlying gameplay input (including keyboard), contain appropriate focus, and restore it when closed.
- **SVG `.hidden` specificity:** Never rely on a weak `.hidden { display: none }` utility on `<svg>` icons if a component rule sets `.icon svg { display: block }` with equal/higher specificity — use `[hidden] { display: none !important; }` or toggle explicit state classes.
- **`<dialog>` + animated `backdrop-filter`:** Animating opacity/transform on a native `<dialog>` that also applies heavy `backdrop-filter: blur(...)` can cause Chromium text-compositing flicker over a WebGL canvas; prefer animating inner content opacity/transform while keeping the backdrop blur layer static or using crisp obsidian glass surfaces (`rgba(10, 14, 22, 0.82)` + `1px` subtle hairline border, avoiding redundant colored left-accent bars on compact cards).

## Recurring failures

Generic stat-card HUD · nested cards and oversized decorative panels · UI covering threats, pickups, player, or the next decision · full-screen overlay containers eating canvas pointer events · text explaining controls that should have been designed as affordances · ignored safe areas · touch controls that look right but emit nothing · layout shifting as values change · debug UI shipped as player UI · HUD text lost against bright scene content · overlays that cannot be operated from the keyboard · a timer inside a live region.
