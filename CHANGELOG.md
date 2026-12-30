# Project history

## v0.3.0

The pack keeps the same 18 skill names. This version adds safer installer upgrades, new guidance for long game projects and a portable Three.js starter. See [GitHub Releases](https://github.com/22nsuk/playable-game-skills/releases) for published versions and archive checksums.

- `install.sh --force` keeps the old folder until its replacement is in place. After a failure or interruption it restores that folder, or keeps it and reports where it is. A copy that stopped partway does not count as installed. `--prune-managed` removes only folders it can identify as its own, instead of trusting the name. Retired skills recorded only by name are kept and reported; a folder with a different ID is kept and is no longer managed.
- `game-director` names the specialist to load before each kind of decision. Its text is half as long, with details in a [starting and finishing](skills/game-director/references/start-and-finish.md) guide. It puts skill names into the host's plan so they survive when the context is compacted, and starts reviews before long verification runs. `threejs-game-director` keeps only what is specific to the browser.
- The shared specialists end with a short pointer to the skill for the next kind of decision. Standalone requests ignore it.
- `game-design` adds guides for [balance tuning](skills/game-design/references/balance-tuning.md) and for [tutorials and story](skills/game-design/references/tutorials-and-story.md). A small helper judges recorded rates and refuses widened targets or failed instrument checks. Content behind a gate is tuned for the players who passed it, and repeated story lines are counted per mode. Screens passed before every round remember the last choice.
- `game-asset-production` reviews every generated image at full size, including limbs, hands, props and edges. A contact sheet can no longer approve a picture.
- `game-feel` tests brief action windows across neighboring states. `game-qa` checks that a new screen or mode leaves ordinary play unchanged and compares measurements in alternation without waiting for a quiet machine. Each measurement serves one named decision. New checks cover large displays, first visits over a slow connection and [saved data](skills/game-qa/references/saved-data.md).
- Delegated briefs in `game-director` set a stopping point and hand over the requested result before optional extras. `game-qa` tests a fixed build while the source may change, and checks that content prepared ahead still fits after a replay, a changed choice or a loaded save. `game-design` reads lines that answer or recall each other together.
- The router accepts `--focus design` for difficulty and balance edits.
- Every skill description now opens with a sentence of at most 160 characters that names when to load it. The validator enforces the length.
- The Flame Dodge evaluator accepts added screens before a match, still requires the original menus in order and taps animated buttons with real touch input.
- The evidence checker requires a separate, undamaged PNG for each capture. The balance helper prints counts, notes thin samples and never passes an exact target. The gameplay evaluator reports a missing observation as NOT RUN and an observed failure as FAIL.
- The npm scripts run from the Windows command prompt. CI runs every offline Python and Node test on Linux and Windows.
- `threejs-game-director` asks for `game-director` before planning and repeats the few rules a long job cannot lose. The directors run the tests of a changed screen right away and name agreed items and review findings that are still open.
- `game-design` checks which player expectations a new rule would change, looks for cheap ways to raise a score and sets a range for how often an event happens. Difficulty is reported per level beside the average. `game-feel` checks that opponents can answer wherever the design lets them.
- `game-qa` covers achievements earned before a feature existed and quitting right after a reward. It runs simulations that never read the clock side by side and sizes test waits from the measured duration.
- `game-design` keeps a bonus or special state distinct when it is toned down. The difference that must remain is named first. A number the user set or approved is never exceeded without the user's decision, and a value that keeps the difference is offered as a tested candidate. When the lead corrects a target it chose alone, the earlier measurements stay and a new series starts from a written plan. Plan items in `game-director` now open with the skill to load and always include the review and the handoff, because bare names were skipped after a compaction. `game-qa` keeps the user's words and the lead's decisions apart in a reviewer brief. A test wait that is too tight is corrected when first found, before the full run.
- The browser tests of the Three.js starter run in a copy of the project made when they start, on their own port. The game, its settings, the tests and their expected values all come from that copy, so editing them during a run cannot change the result. Vite reads `.env` files from the project when the build or server starts. Start them with `npm run verify:visual` or `npm test -- <files>`. The copy is a new folder in `.test-runs/` and stays there as it was tested, with its build, results and new baselines. With the starter's settings, nothing else in the project is written to, so `verify:release` no longer changes `dist/`. Deliver the build from the run that passed, and copy new baselines to the same place in the project after checking them. Running `npx playwright test` directly now stops with the command to use. Existing projects keep their setup until they adopt `scripts/run-tests.mjs`. Adopt it together with the `test` and `verify` scripts in `package.json`, the guard, `baseURL` and `webServer` in `playwright.config.ts`, `envDir`, the `keepBuildWithRun` plugin and the server settings in `vite.config.ts`, and the `.test-runs/` line in `.gitignore`. Exclude `.test-runs/` from other tools that scan the whole project, such as ESLint or Vitest.
- The Three.js starter keeps its rules, numbers and drawing apart and runs in fixed steps, so it plays the same at any display rate. A recorded run and a [guide](skills/threejs-gameplay-systems/references/portable-rules.md) help move the rules to another engine. The character faces where it moves, sound and play stop while the graphics connection is lost, and the HUD stays readable on large displays.
- The canvas check fails a canvas of one color, whatever the color, and ignores the HUD above it and the border around it, also when CSS scales, turns or animates the canvas. Capture manifests whose files would overwrite each other are rejected, including through linked folders. The starter generator no longer copies into its own folder.
- The VFX kit supports orthographic cameras, shows rings, domes and lightning from their front side and closes the vortex without a seam. Games that copied the kit keep their copy until they replace it.

## [v0.2.0](https://github.com/22nsuk/playable-game-skills/releases/tag/v0.2.0) — 2026-12-23

First official release of Playable Game Skills. This establishes a versioned snapshot of the 18 skills in the independent repository.

- Start with `game-router` and use the shared director, design, art direction, asset production, game feel and QA skills across engines.
- Build with ten Three.js specialists or the Godot 4 GDScript skill. Try Relay in the browser, Night Ferry for turn-based play, or Sunskip and Foxglove Isles for real-time 2D and 3D.
- Check routing decisions in English and Korean. Replay games with real input and keep evidence separate for each runtime.
- Install the same pack for Codex, Claude Code and Antigravity. Existing installations retain their skill names and installer records. Follow the [migration guide](MIGRATION.md) if you still track the archived repository.

The release archives contain `skills/`, `install.sh` and `LICENSE`. Use the full source checkout for the evaluation suite. The skill files are unchanged from the [last shared revision](https://github.com/22nsuk/playable-game-skills/commit/94bfc8ecaa5d0e3a682cf20b0ce720ad2c546215).

## Independent repository

Playable Game Skills continues development at [22nsuk/playable-game-skills](https://github.com/22nsuk/playable-game-skills). The move preserves Git history, the original license, skill names and the local installer's existing management files. See [migration instructions](MIGRATION.md) for updates to existing installations.

## Earlier work

The links below point to the previous repository. Its pull request numbers and discussions belong to that repository. The last shared main revision is [94bfc8e](https://github.com/22nsuk/playable-game-skills/commit/94bfc8ecaa5d0e3a682cf20b0ce720ad2c546215).

| Previous PR | Change |
| --- | --- |
| [#1](https://github.com/22nsuk/threejs-game-skills/pull/1) | Portable asset workflows and genre-aware verification |
| [#2](https://github.com/22nsuk/threejs-game-skills/pull/2) | Prior user decisions, interface design and scaffold input release |
| [#3](https://github.com/22nsuk/threejs-game-skills/pull/3) | Shorter skill descriptions |
| [#4](https://github.com/22nsuk/threejs-game-skills/pull/4) | Intent routing and production build checks |
| [#5](https://github.com/22nsuk/threejs-game-skills/pull/5) | Engine-neutral installation and validation |
| [#6](https://github.com/22nsuk/threejs-game-skills/pull/6) | Game router and bilingual routing evaluations |
| [#7](https://github.com/22nsuk/threejs-game-skills/pull/7) | Shared gameplay design |
| [#8](https://github.com/22nsuk/threejs-game-skills/pull/8) | Shared QA and runtime evidence |
| [#9](https://github.com/22nsuk/threejs-game-skills/pull/9) | Godot 4 GDScript and Night Ferry |
| [#10](https://github.com/22nsuk/threejs-game-skills/pull/10) | Real-time 2D and 3D starters and optional Godot AI MCP |
| [#11](https://github.com/22nsuk/threejs-game-skills/pull/11) | Playable result evaluations |
| [#12](https://github.com/22nsuk/threejs-game-skills/pull/12) | Shared director and replay comparisons |
| [#13](https://github.com/22nsuk/threejs-game-skills/pull/13) | Game feel and response checks |
| [#14](https://github.com/22nsuk/threejs-game-skills/pull/14) | Art direction and the offline frame viewer |
| [#15](https://github.com/22nsuk/threejs-game-skills/pull/15) | Asset production and the cross-engine lantern exercise |

The original [Three.js Game Skills](https://github.com/majidmanzarpour/threejs-game-skills) was created by Majid Manzarpour.
