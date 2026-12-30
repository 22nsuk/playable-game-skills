# Playable Game Skills

[한국어](README.ko.md) · [Install](#install) · [Starter projects](#starter-projects) · [Migration](MIGRATION.md) · [Project history](CHANGELOG.md)

**Design a game, build a playable slice, then play it again after each change.** This pack gives Codex, Claude Code and Antigravity a shared workflow for game development. Keep your engine, project and target platform. No paid API key is required.

> **Moving from 22nsuk/threejs-game-skills?** The skill names are unchanged. [Switch your update source](MIGRATION.md) to receive future changes.

## Choose a workflow

| Task | Where to start |
| --- | --- |
| Identify the game, engine or scope | [Game Router](skills/game-router/SKILL.md) |
| Build, port or upgrade a game | [Game Director](skills/game-director/SKILL.md) coordinates design, implementation and replay |
| Plan or refine one part | [Design](skills/game-design/SKILL.md) · [Art direction](skills/game-art-direction/SKILL.md) · [Asset production](skills/game-asset-production/SKILL.md) · [Game feel](skills/game-feel/SKILL.md) |
| Check the result | [Game QA](skills/game-qa/SKILL.md) records what ran on each target |

The pack includes dedicated support for [Three.js browser games](skills/threejs-game-director/SKILL.md) and [Godot 4 GDScript](skills/godot4-gdscript/SKILL.md). For other engines and native hosts, use the shared guidance with the project's own build and testing tools. A browser pass covers only the browser target.

## Install

**Pinned install: `v0.3.0`.** Once `v0.3.0` appears on [GitHub Releases](https://github.com/22nsuk/playable-game-skills/releases), download its ZIP or tar.gz and compare the archive's SHA-256 digest with the matching entry in that release's `SHA256SUMS`. Extract the archive and run `bash install.sh --codex` from the extracted folder. Use `--claude` or `--antigravity` for the other agents. For the full source at that tag, use `git clone --branch v0.3.0 --depth 1 https://github.com/22nsuk/playable-game-skills.git`.

**Upgrading from `v0.2.0`?** Do not run its `--prune-managed`: a name in an old list can refer to a folder you created. Use the new installer instead. It skips existing folders by default and prunes a retired skill only when the recorded ID matches the folder's ID. `--force` still replaces same-named folders, including your own; back up local edits first.

### Track the default branch

Choose the command for your agent. These examples install all skills globally. Review existing skills with matching names before using unattended installation. Use a single installation method per destination.

Install all skills for Codex:

```bash
npx skills add 22nsuk/playable-game-skills --skill '*' -a codex -g -y
```

Install all skills for Claude Code:

```bash
npx skills add 22nsuk/playable-game-skills --skill '*' -a claude-code -g -y
```

Install all skills for Antigravity:

```bash
npx skills add 22nsuk/playable-game-skills --skill '*' -a antigravity -g -y
```

If your installed `skills` CLI does not support one of these targets, install from a cloned checkout instead: `./install.sh --codex` for Codex, `./install.sh --claude` for Claude Code, `./install.sh --antigravity` for Antigravity, or `./install.sh --all` for Codex and Claude.

For a local copy, clone the repository and choose the matching installer option in Bash.

```bash
git clone https://github.com/22nsuk/playable-game-skills.git
cd playable-game-skills
# Choose one of the following
./install.sh --codex
./install.sh --claude
./install.sh --antigravity
./install.sh --all
```

The local installer copies each skill into the selected agent skills directory. It skips existing names unless you pass `--force`. Skipping a previously unmanaged skill leaves it unmanaged.

Read-only source directories are supported. The installer gives the owner access to staged directories so it can create recovery markers and remove retired copies, including older installations with read-only subdirectories. It leaves source permissions, regular files and symlink targets unchanged.

The installer needs `flock` or Perl with `flock` support. It locks each target directory from the start of recovery through the final manifest update. If two runs overlap on the same target, the second exits with an error. Retry it after the first finishes. Installations into separate directories can proceed together.

Each target keeps its own `.threejs-game-skills-managed` list. An empty list is valid, including when all names were skipped. The installer records each completed skill before copying the next one. It also gives each copy an id, stored in the skill folder as `.threejs-game-skills-managed.id` and beside the list in `.threejs-game-skills-managed.ids`. Keep both files. They prove that a folder came from this installer.

`--force` replaces every folder with the same name as a shipped skill, including your own. The installer first renames the old folder to `.threejs-game-skills-managed.previous.<name>.<id>` in the same directory. The same run deletes that folder once the replacement is in place. If the replacement fails or you interrupt it, the installer puts the old folder back. A later run never deletes a folder kept under that name. Once restored, it is an ordinary skill folder again, so `--force` and `--prune-managed` apply to it as usual.

`--prune-managed` removes installed skills that the pack no longer ships. It waits until all copies for that target succeed, and removes a folder only when both ids match. A different folder that took over a managed name is kept and dropped from the list. Installations made before ids existed recorded only names, sometimes including skipped folders. Pruning keeps those, prints `Keeping unverified skill`, and leaves the decision to you. `--force` gives the skills still in the pack an id. Avoid running an earlier version of the installer on the same target. It still prunes by name alone, can lose the old folder when a replacement fails, and leaves skills it replaces without an id.

If installation or pruning stops, even through a forced termination such as `SIGKILL`, rerun the installer for the same target. If the whole replacement was already in place, it stays, and the old folder is kept as a backup. If a prune was already recorded, the skill stays removed and its folder is kept too. Otherwise the installer restores the old folder, unless something else now occupies its path. If only part of a folder was copied or removed, the installer moves that part into a new `.install.*` directory, prints its location once, and restores the old folder or installs the skill again. If it cannot tell whether a folder is such a part, it leaves the folder in place and asks you to check it. Rerun the installer before you edit a skill whose installation was stopped. Where moving a folder means copying it, a finished copy can still have its staged source beside it. If you then only delete text from the end of a file, the installer takes the file for a cut-off copy. It moves your edited folder into the printed `.install.*` directory and restores the previous version or installs the skill again. Every run prints where a kept folder is. Move or delete that folder after checking it. The `.threejs-game-skills-managed.pending.*` and `.cleanup.*` directories guide this recovery, so leave them in place. If another program put a file such as `.DS_Store` into one of them, the installer leaves it, reports it and continues. A `.leftover.*` directory is no longer needed and can be deleted.

Replacing or pruning a managed skill needs permission to create a temporary marker inside its folder. A forced termination can also leave a hidden `.install.*` staging directory. The next run compares it with the installed folder to find an unfinished copy, so rerun the installer before deleting it. Look inside first, as it can hold an unfinished copy that you edited or, from an earlier version, a replaced folder.

```bash
./install.sh --codex --force
```

## Starter projects

Use a new destination for each starter. The examples are optional. Keep an existing game's runtime and layout.

| Engine | Example | Try in play |
| --- | --- | --- |
| Godot 4 GDScript | [Night Ferry](skills/godot4-gdscript/references/night-ferry.md) | Collect lanterns, reject a return through the wake and reach the harbor by either route. |
| Godot 4 GDScript | [Sunskip and Foxglove Isles](skills/godot4-gdscript/references/realtime.md) | Jump, pause and retry in 2D and 3D. |
| Three.js web | [Relay](skills/threejs-gameplay-systems/assets/threejs-vite-game/) | Collect eight relays with keyboard or touch and check the final score and timer. Its rules can be [moved to another engine](skills/threejs-gameplay-systems/references/portable-rules.md). |

See [gameplay evaluations](evals/gameplay/README.md) for repeatable checks, including the same [lantern](evals/gameplay/lantern.svg) in two engines.

## Use The Skills

Open the target project or an empty folder. Name `game-router` in your prompt, use `$game-router` in Codex or `/game-router` in Claude Code. For example:

```text
Use game-router to fix input focus in orchard/, our Godot 4 GDScript game.
Leave the Three.js demo in examples/ alone.
```

The router preserves the selected game and engine version. It distinguishes planning, focused changes, whole-game work and checks without repairs. If you delegate a new game's engine choice, it selects a suitable stack before continuing. For existing Godot projects the router checks the active scene, engine version and scripting language. It keeps Godot 3, C# and unresolved versions or languages on the project's own workflow.

For rules, balance or level design, you can use [game-design](skills/game-design/SKILL.md) before choosing an engine. It works on its own. For example:

```text
Use game-design to plan an untimed island puzzle. Show the first board,
one legal move, a rejected move and the next choice. Design only.
```

For a design request, expect a plan or critique and proposed playtest criteria. For a new game, carry the same brief, loop contract and encounter or board plan into implementation. For playtests and build verification, [game-qa](skills/game-qa/SKILL.md) works independently with the project's tools. Try `Use game-qa to test retry on the Windows export and report the result without changing the game.`

To tune difficulty, state the change you want and add your own results.

```text
Use game-design to make the later levels of this game a little harder. Keep level 1 as it is.
I won level 1 three times out of three and level 5 once in four tries.
```

The [balance guide](skills/game-design/references/balance-tuning.md) sets a target first, checks the bot or simulation and compares with the version you have now. Content that players unlock is tuned for the players who unlock it. Its [helper](skills/game-design/scripts/check_balance.py) reports PASS, FAIL or UNDECIDED from recorded counts. The [tutorial and story guide](skills/game-design/references/tutorials-and-story.md) covers lessons players complete by doing and stories that can grow.

Use [game-art-direction](skills/game-art-direction/SKILL.md) for a visual brief or creative critique before choosing an engine. For an edit, pair it with the project's tools.

```text
Use game-art-direction to critique these game screenshots. Keep the woodcut style.
Explain how to distinguish the ferry, reefs and wake without relying on hue.
Give me a direction and a check for the next frame. No edits or asset generation.
```

The [visual brief](skills/game-art-direction/references/visual-brief.md) connects a player's decision to forms, palette, materials, UI and effects. For implementation, compare the same moment and a difficult variation at play size. Open [the frame viewer](skills/game-art-direction/assets/compare.html) from a local copy to compare two captures in color or grayscale. It needs no server or upload.

Use [game-asset-production](skills/game-asset-production/SKILL.md) for a game asset list, deliverable files or integration in the selected project.

```text
Use game-asset-production to import my existing lantern art into the pickup and counter.
Keep the original files and rules. Use local tools only.
Show the source and runtime paths and verify the pickup and the next move.
```

The [production record](skills/game-asset-production/references/production-record.md) follows reuse, credits, permitted costs and pending jobs. The [media checks](skills/game-asset-production/references/media-checks.md) cover illustrations and generated images, sprites, materials, models, animation and audio. An inventory alone stops before creation. A file delivery alone leaves the game unchanged. Try the [two-engine exercise](evals/gameplay/README.md#one-asset-in-two-games) without a provider.

Use [game-feel](skills/game-feel/SKILL.md) on its own or with an engine specialist to improve a particular interaction. Try this in an existing game.

```text
Use game-feel to fix jump response immediately after retry.
Keep the jump height and level layout. Compare retry from the ground and in midair.
```

The [response tests](skills/game-feel/references/response-tests.md) cover timing, movement, rejection, recovery and cues with reduced motion or muted sound. Expect a comparison of what the game accepted, what the player could perceive and what they could do next.

For whole games, ports and broad upgrades, start with [game-director](skills/game-director/SKILL.md). It coordinates one play and improvement cycle with the chosen engine workflow. Try this in a project you want to improve.

```text
Use game-director to finish this Godot 4 GDScript puzzle for desktop.
Keep the current controls and both solutions. Play it first, improve the
first session, then replay both routes and check restart. No paid assets.
```

For an existing game, expect an initial playthrough before changes when possible. For a new game, the first playable scene serves as the comparison point. Each pass addresses an observed problem, repeats the same input and tries a second path. The [play record](skills/game-director/references/play-record.md) keeps decisions, evidence and remaining work together. For a fixed request, state any limit on time or attempts.

When upgrading an existing installation, refresh the router and affected specialists together with `game-director`, `game-design`, `game-art-direction`, `game-asset-production`, `game-feel`, `game-qa` and `godot4-gdscript`. The local installer skips existing folders by default. Review local changes before using `--force`.

For an existing Godot 4 GDScript game, try `Use godot4-gdscript to fix pause and resume in harbor/. Keep Godot 4.3 and test the existing scene.` For new examples, see [Godot starters](#godot-4-gdscript).

For a known Three.js browser game, you can start directly with the director:

```text
Use threejs-game-director to build a premium futuristic tower defense game from scratch.
Automatically use the relevant gameplay, graphics, VFX, UI, asset generation, audio, debug,
and QA skills. Build a playable loop first, then iterate until it passes browser,
mobile, visual, UI, performance, and release checks.
```

All runners share the same `SKILL.md` files and auto-discover the skills once installed; the prompt above works in any of them:

- **Claude Code** reads skills from `~/.claude/skills` and routes from each `SKILL.md` description. Invoke the director with `/threejs-game-director`, or just name it in a prompt — it loads the sibling skills itself.
- **Codex** discovers global skills in `~/.agents/skills` through the public install above. Each skill's `agents/openai.yaml` supplies its display name and a short `$skill-name` kickoff prompt. Use `$threejs-game-director` or name it naturally. The checkout's local `--codex` installer also supports the legacy `~/.codex/skills` location; avoid installing duplicate copies in both roots.
- **Antigravity** discovers global skills in `~/.gemini/config/skills` (via the public install above or `./install.sh --antigravity`) and workspace skills in `.agents/skills`. Name `threejs-game-director` in your prompt — it activates via progressive disclosure and loads sibling skills automatically.

Choose the workflow by what you want done, not by the engine name alone: advice or planning does not start a build; a focused edit uses the relevant specialist; a playtest uses the existing game and reports observations without unsolicited fixes or release work. Check the requested game and runtime before choosing tools. Expo Web can use the browser workflow for its web target. In a WebView, browser evidence covers only the web game, not the native host. Use the project's own workflow for native targets and other engines; reuse only guidance that applies.

For a requested new Three.js browser game or broad upgrade, the agent should:

- Apply `game-director` once with `threejs-game-director` for the browser workflow. Either director can be invoked directly.
- Use `game-design` for new games and substantial redesigns. Reuse an adopted design when one exists.
- Load sibling skills phase-by-phase for gameplay systems, AAA graphics, AAA VFX, UI, debug/profile, QA/release, 3D generation, image generation, and audio generation when the request calls for them.
- Use the bundled scaffold internally when starting from an empty folder.
- Create or update the game code in your project.
- Establish art direction, gameplay camera scale, and a representative playable scene before expanding levels or asset families.
- For substantial builds, preserve constraints, completed work, pending asset jobs, and next actions in a compact project note so corrections do not restart completed generation.
- Run checks appropriate to the change: full games include production builds, real input, screenshots, canvas pixels, supported viewports, and motion evidence when animated models matter.
- Put detailed evidence and the premium visual scorecard in a project artifact; keep the final answer focused on what works and remaining risks.

Users generally should not need to run the scaffold or QA helper scripts directly. Those scripts are packaged so the skills can use them as part of the workflow.

Background tools, subagents, native async execution, user-steering delivery, and reasoning settings depend on the host. Installing these skills does not enable an API feature or change your model settings. When delegation is unavailable, the agent works directly.

## Optional API Keys

The core Three.js skills work without paid API keys. When an authorized provider route is unavailable, credentials are missing in the active environment, or credits are exhausted, the director continues independent work and uses appropriate native, procedural, or licensed local assets within scope, reporting the affected limitation. Temporary failures trigger bounded recovery of the existing job, not an immediate downgrade or duplicate paid submission. Explicitly procedural or no-external-service requests remain procedural. Add keys only when you want the agent to generate external models, images, or audio.

Never commit API keys or put them in browser-side game code, agent command arguments, or chat. A configured key is not authorization to transfer assets or incur charges. These skills use provider APIs from local agent tooling, then save generated assets into your game project.

| Provider | Skill | Environment variable | Use cases | Key setup |
| --- | --- | --- | --- | --- |
| Tripo API | `threejs-3d-generator` | `TRIPO_API_KEY` | Tripo v3 text/image/multiview to 3D (`H3.5` / `v3.5`, `P2`, `v3.1`), game-ready GLB/FBX hero models, vehicles, props, buildings, weapons, retexturing (`v3.5`), rigging (`v3.0`/`v2.5`), animation retargeting, decimation, mesh conversion. | [Tripo quick start](https://platform.tripo3d.ai/docs/quick-start) and [Tripo API overview](https://www.tripo3d.ai/api). |
| Gemini image API | `threejs-image-generator` | `GEMINI_API_KEY` | Concept art, image-to-3D source images, texture references, decals, skies, backgrounds, icons, logos, GUI art, title/menu art. | [Gemini API key docs](https://ai.google.dev/gemini-api/docs/api-key) and [Google AI Studio keys](https://aistudio.google.com/app/apikey). |
| ElevenLabs API | `threejs-audio-generator` | `ELEVENLABS_API_KEY` | SFX, music tracks and loops, ambience loops, UI sounds, announcer lines, dialogue TTS, voice conversion, audio cleanup, game audio manifests. | [ElevenLabs quickstart](https://elevenlabs.io/docs/eleven-api/quickstart) and [API authentication](https://elevenlabs.io/docs/api-reference/authentication). |

Configure keys securely in the agent's execution environment before starting it. The examples below use placeholders; do not paste real keys into agent prompts or commands.

macOS/Linux with `zsh` or `bash`:

```bash
export TRIPO_API_KEY="..."
export GEMINI_API_KEY="..."
export ELEVENLABS_API_KEY="..."
```

For local runners, configure exported variables through your shell or approved secret-management setup and start the agent with that environment. The skill does not source shell profiles to discover credentials.

Windows PowerShell, current terminal session only:

```powershell
$env:TRIPO_API_KEY = "..."
$env:GEMINI_API_KEY = "..."
$env:ELEVENLABS_API_KEY = "..."
```

Windows PowerShell, persistent for your user account:

```powershell
[Environment]::SetEnvironmentVariable("TRIPO_API_KEY", "...", "User")
[Environment]::SetEnvironmentVariable("GEMINI_API_KEY", "...", "User")
[Environment]::SetEnvironmentVariable("ELEVENLABS_API_KEY", "...", "User")
```

After setting persistent Windows variables, restart your terminal, Codex, Claude Code, or Antigravity so the agent process can see the new environment.

The director skill includes a credential probe for the current execution environment. Run it from wherever you installed the skills:

```bash
# Claude Code
bash ~/.claude/skills/threejs-game-director/scripts/probe_asset_credentials.sh
# Codex
bash ~/.agents/skills/threejs-game-director/scripts/probe_asset_credentials.sh
# Antigravity
bash ~/.gemini/config/skills/threejs-game-director/scripts/probe_asset_credentials.sh
```

It prints `TRIPO_API_KEY=SET|MISSING` (and the same for Gemini and ElevenLabs) without printing key values. `MISSING` describes only that process's environment, and `SET` does not validate the key or authorize use. The probe no longer loads shell profiles; restart the agent with securely configured variables if necessary.

Provider notes:

- Tripo is optional but useful for high-value 3D surfaces that procedural code alone rarely makes premium: hero vehicles, bosses, weapons, buildings, creatures, props, and textured GLB/FBX assets.
- Gemini image generation is optional but useful before Tripo image-to-3D and for high-quality texture, sky, icon, logo, decal, and GUI sources. A suitable authorized native image tool can also be used if its output can be integrated; do not silently switch a specifically requested provider.
- ElevenLabs is optional but useful for making games feel finished through interaction SFX, music, ambience, UI feedback, voice, and cleanup.
- Google also supports `GOOGLE_API_KEY`, but these skills standardize on `GEMINI_API_KEY` for clarity.
- Use provider-side key restrictions and quotas where available. ElevenLabs documents endpoint scopes, credit quotas, and secret-key handling; Google recommends environment variables and is migrating Gemini users toward auth keys.

## Best Entry Points

- Use `game-router` to select the project and workflow, including for mixed repositories, engine comparisons, ports and games with multiple targets.
- Use `game-director` to coordinate a whole build, port or broad upgrade across design, implementation and repeated play.
- Use `game-design` for playable rules, player decisions, pacing, progression, level design and acceptance criteria in any engine.
- Use `game-art-direction` for visual identity, silhouette and palette decisions across the whole player view.
- Use `game-asset-production` for sourcing, adaptation, asset delivery and in-game checks with the relevant specialist.
- Use `game-feel` to add or retime a player action, and for control response, movement weight and readable feedback.
- Use `game-qa` for playtesting, performance measurement, build checks and evidence review across engines.
- Use `godot4-gdscript` for Godot 4.x GDScript scenes, input, physics, gameplay and engine checks. The following entries cover the Three.js workflow.
- Use `threejs-game-director` for whole-game builds, broad upgrades, or whole-game release preparation targeting a Three.js browser game.
- Use `threejs-gameplay-systems` for mechanics, architecture, real-time or turn-based/puzzle/cozy loops, input, camera, applicable physics, progression, and game feel.
- Use `threejs-aaa-graphics-builder` when screenshots look basic or the game needs stronger models, materials, lighting, world detail, surface shaders, or render polish.
- Use `threejs-aaa-vfx-builder` for AAA combat, ability, spell, weapon, explosion, shield, trail, boost, or environmental VFX, depth-softened particles, custom VFX shaders, and optical impact post-passes.
- Use `threejs-game-ui-designer` for HUDs, menus, overlays, responsive layout, safe areas, icons, touch controls, and text fit.
- Use `threejs-debug-profiler` for black screens, runtime errors, loading issues, resize/mobile bugs, performance, draw calls, triangles, textures, and memory.
- Use `threejs-qa-release` for Three.js browser playtests, web builds, screenshots, canvas pixels, target-device browser checks, and web release readiness.
- Use `threejs-3d-generator` for Tripo API text/image-to-3D models, texture, rigging, animation, conversion, and GLB/FBX game assets.
- Use `threejs-image-generator` for native-tool or Gemini-generated concepts, image-to-3D inputs, textures, decals, skies, backgrounds, icons, logos, GUI art, and title/menu art.
- Use `threejs-audio-generator` for ElevenLabs SFX, music, ambience, UI sounds, voice/TTS, voice conversion, cleanup, and Three.js audio integration.

For a whole Three.js browser game build or broad upgrade, start with `threejs-game-director` and let it pull in the specialists.

## What Good Usage Looks Like

For a new game:

```text
Use threejs-game-director to create a AAA-inspired hover racing game from scratch.
Make it playable, add premium track visuals, vehicle feel, HUD, SFX hooks, desktop and
mobile controls, and run the full verification pass before reporting done.
```

For visual upgrades:

```text
Use threejs-game-director to upgrade this Three.js game from prototype visuals to
premium browser-game quality. Use the AAA graphics, AAA VFX, UI, image, 3D, audio, debug,
and QA skills as needed. Include the visual scorecard and evidence from active-play
screenshots.
```

For AAA combat or ability VFX:

```text
Use threejs-aaa-vfx-builder to upgrade this game's spells, weapons, and impact effects
with distinct 3D silhouettes, anticipation -> impact -> aftermath choreography,
depth-softened particles, selective HDR bloom, and motion verification.
```

For an existing broken game:

```text
Use threejs-game-director to debug and finish this Three.js game. First get it running,
then improve gameplay feel, UI, graphics, performance, and release verification until
the remaining risks are explicit.
```

For asset-heavy games:

```text
Use threejs-game-director to build a premium space dogfight game. Use threejs-image-generator
for concepts, skies, decals, icons, and GUI art; use threejs-3d-generator for hero ships
and weapons when credentials are available; use threejs-audio-generator for SFX and
ambience. If generation is blocked, report the credential probe output and fallback plan.
```

## Expected Evidence

### All engines

Use the adopted game rules to select inputs, transitions, expected feedback and the next action. Report PASS, FAIL or NOT RUN per behavior and target. Keep the build, runtime and revision attached to every observation. A web preview, an exported desktop player, a simulator, a physical device and a headless rules run cover different claims. Browser emulation stays under web. Use the project's own tools for collection.

For repeatable verification, [runtime evidence](skills/game-qa/references/runtime-evidence.md) defines an optional plan and examples. From the game project, substitute the installed skill directory below.

```sh
python3 <game-qa-dir>/scripts/check_qa.py artifacts/qa.json --plan-only
# Run the requested checks and record one result per declared case.
python3 <game-qa-dir>/scripts/check_qa.py artifacts/qa.json
```

A failed, blocked, mismatched or missing result prevents a successful coverage check. On a replay, add `--baseline-plan artifacts/first/qa.json` to require the earlier checks in the new plan. Validate the earlier results separately. This helper checks records and supporting files. It cannot run a game, judge play or replace platform-specific verification.

### Godot 4 GDScript

For existing projects, keep the active scene, engine version and input map. The [real-time guide](skills/godot4-gdscript/references/realtime.md) covers 2D and 3D movement, collisions, camera-relative controls, pause and retry. Choose one self-contained desktop example for a new directory. Use a matching Godot 4 executable. The pack installs neither Godot nor plugins.

| Starter | Goal | Keyboard |
| --- | --- | --- |
| [Night Ferry](skills/godot4-gdscript/references/night-ferry.md) (default) | Collect three lanterns and dock without crossing your wake | Arrow keys |
| Sunskip (real-time 2D) | Jump across three gaps to the sun flag | A/D or left/right arrows and Space |
| Foxglove Isles (real-time 3D) | Cross the lagoon and touch the sun | WASD and Space |

Press R to retry. The real-time examples also use P to pause or resume.

```sh
python3 skills/godot4-gdscript/scripts/create_game.py ../night-ferry
python3 skills/godot4-gdscript/scripts/create_game.py --template realtime-2d ../sunskip
python3 skills/godot4-gdscript/scripts/create_game.py --template realtime-3d ../foxglove

# Substitute the chosen directory for ../sunskip
godot --headless --path ../sunskip --script res://tests/check.gd
godot --path ../sunskip --script res://tests/check.gd
godot --path ../sunskip
```

The creator refuses existing destinations. Direct Godot commands use your current profile, so isolate user data for repeatable tests. The repository tests do this per process.

[Optional Godot AI MCP](skills/godot4-gdscript/references/godot-ai.md) adds project-specific editor inspection, live input and game captures. Use an authorized connection with a matching editor. New Godot AI v4 installs need Godot 4.7+ in the 4.x series. For an older project, keep its engine and use the CLI. The optional [editor probe](skills/godot4-gdscript/scripts/probe_editor.py) requires a separate environment with the matching Godot AI package. Ordinary setup and CI require no MCP server.

Keep [headless checks, rendered input and exports](skills/godot4-gdscript/references/verification.md) separate. A web export still uses the Godot workflow. In the optional routing CLI, use `--engine godot4-gdscript` for a confirmed match, and `--engine godot` for other Godot workflows.

### Three.js browser games

For a complete Three.js browser game, add the following checks. Narrow edits use the affected subset.

- `npm run build`
- local browser run
- browser console and page error check
- Playwright screenshot
- canvas nonblank pixel check, plus the inspector's measured metrics (color entropy, edge density, luminance contrast, render budget rows)
- supported-viewport checks (desktop and mobile by default)
- interaction check for the main control path
- game design brief, core loop contract, and level/encounter/board plan for broad game creation
- performance snapshot when graphics, assets, shaders, or post-processing changed
- technical art budget target-vs-actuals when premium graphics changed
- UI text-fit, overlap, safe-area, and touch-target checks when UI changed
- visual scorecard with measured evidence for premium, AAA, showcase, or less-basic claims
- visual test harness decision (screenshot baselines added/extended/skipped) for release-ready visual QA
- genre-appropriate bot playtest metrics for release-ready gameplay claims: valid and invalid actions, rule-state changes, deterministic replay, and applicable continuation/recovery for turn-based, puzzle, or cozy play; retain real-time checks for real-time components
- generated asset paths and task IDs, or an accurate provider/tool availability and limitation report, when generated assets are in scope
- short motion captures for animated models and signature multi-phase VFX: rig deformation, clip transitions, foot sliding, anticipation → impact → aftermath timing, and attack/contact sync
- a current-run manifest declaring required viewport/state captures and artifact paths, with acknowledged states and a matching run ID

Premium/AAA claims should not rely on a static scene, placeholder cubes, generic stat-card HUDs, or unverified screenshots. The game should have an active playable loop and a filled visual scorecard.

## Skill System

- `game-router` selects a workflow by intent, engine and runtime. Its optional Python helper accepts one interpreted target per invocation. Use web, native or headless for the runtime. Native QA records further distinguish desktop, simulator and device.
- `game-director` leads broad builds and upgrades. The router keeps its target route names and lists the shared director first, then an applicable engine skill. A table in the director names the design, art direction, asset production, response tuning or QA skill to load before each kind of decision. The director writes those names into the host's plan, so they remain after a long session is compacted.
- `threejs-game-director` remains the direct Three.js web entry point and owns browser specialists, premium criteria, asset recovery and browser evidence.
- `godot4-gdscript` handles the Godot 4 GDScript implementation and verification steps. Verification-only tasks start with `game-qa`.
- `game-design` owns the shared design brief, core loop contract, level plan, genre patterns, balance targets, tutorials, story structure and playtest criteria. Use `--intent edit --focus design` to retune difficulty or balance in a known project.
- `game-art-direction` guides visual identity and readability. Use `--intent art` for a brief or critique alone and `--intent edit --focus art` with the project facts for implementation. Specific asset jobs and isolated rendering fixes stay with their specialists.
- `game-asset-production` handles asset inventories and delivery. Use `--intent assets` for a standalone inventory or engine-independent files. Use `--intent edit --focus assets` with the project facts for integration. Add the relevant specialties, for example `--focus assets image model` for a Three.js web concept followed by model generation.
- `game-feel` leads focused response tuning across engines. Use `--focus feel` on router edits. The matching engine workflow supplies implementation details, including [Three.js examples](skills/threejs-gameplay-systems/references/game-feel.md) and [Godot movement](skills/godot4-gdscript/references/realtime.md).
- `game-qa` owns the shared playtest workflow, measurements, [saved data checks](skills/game-qa/references/saved-data.md) and target-specific evidence. For Three.js web verification, the router lists it before `threejs-qa-release`.
- `threejs-gameplay-systems` implements the loop and levels with rules, controls, camera, physics, and feedback such as hitstop, screenshake and easing. [Portable rules](skills/threejs-gameplay-systems/references/portable-rules.md) explains how to keep them apart from the browser and move them.
- `threejs-aaa-graphics-builder`: visual scorecard with calibration anchors, technical art budgets, PBR/surface shader cookbook, asset architecture, models, materials, lighting, render polish.
- `threejs-aaa-vfx-builder`: real-time AAA game VFX: 5-beat choreography, anti-circle 3D topology diversity, 2-pass HDR `DepthTexture` soft particles & contact rims, procedural noise/flowmap atlases, dynamic trails/lightning, bone-anchored cast/muzzle anticipation, and optical impact post-passes.
- `threejs-game-ui-designer`: HUDs, menus, overlays, responsive UI, icons, safe areas, UI states.
- `threejs-debug-profiler`: scene/runtime/render bugs, mobile bugs, performance profiling, renderer metrics.
- `threejs-qa-release`: browser QA, screenshots, canvas pixels with measured metrics, visual test harness, bot playtests, responsive checks, production build, release risk report.
- `threejs-3d-generator`: Tripo API text/image-to-3D, texture, auto-rig, animation, conversion, download, checkpoint/resume, staged inspection, and Three.js import guidance.
- `threejs-image-generator`: native-tool or Gemini image generation for concepts, textures, decals, skies, icons, GUI art, and image-to-3D inputs.
- `threejs-audio-generator`: ElevenLabs-backed SFX, music, ambience, UI sounds, voice/TTS, voice conversion, cleanup, and Three.js audio integration.

## Packaged Resources

Installed skills are self-contained. They do not depend on root docs, root scaffolds, root prompts, or root checklists.

- `skills/`: the full public package. Each skill owns its required `SKILL.md`, `references/`, `scripts/`, and `assets/`.
- [Genre design patterns](skills/game-design/references/genre-design.md) cover real-time, discrete, open-ended and hybrid play. The former gameplay reference points here for older links.
- `skills/game-design/scripts/check_balance.py`: judges recorded success rates against targets set before the runs. It rejects widened targets and stops when an instrument check fails. It needs only Python 3 and runs no game.
- `skills/threejs-gameplay-systems/assets/threejs-vite-game/`: packaged game scaffold for empty projects. Rules, numbers and drawing are separate, and a recorded run checks the rules without a browser. Includes development-only test hooks, a seeded RNG, visual and bot test templates, and a production preview smoke test.
- `skills/threejs-aaa-vfx-builder/assets/vfx-kit/`: drop-in strict-TypeScript VFX starter kit (deterministic timeline curves, procedural seamless 4-channel noise atlas & 2D curl flowmap, parametric VFX geometry, camera-facing lightning/trails, NaN-safe depth-softened shaders, and optical `ImpactPostPass`).
- `skills/threejs-qa-release/scripts/inspect-threejs-canvas.mjs`: packaged browser/canvas inspection helper: pixel metrics and render-budget rows. `--manifest` captures every declared viewport/state in one browser and prints one summary line per capture; explicit `--state` captures require an awaited matching acknowledgment.
- `skills/threejs-aaa-graphics-builder/assets/scorecard-anchors/`: calibration reference screenshots for the visual scorecard.
- `skills/threejs-game-director/scripts/check_evidence.py`: `--manifest` validates a declared capture set and run ID without scanning historical reports. The legacy `--report` interface checks cited artifact files but cannot prove freshness or complete capture coverage. Neither replaces visual inspection or gameplay tests.
- `skills/threejs-game-director/scripts/probe_asset_credentials.sh`: prints `KEY=SET|MISSING` for all three providers in the active environment without sourcing shell profiles.
- `scripts/`: local validation helpers for maintainers.
- `install.sh`: local installer for working on this checkout.

## Maintainer Checks

### Adding a skill

Place each skill directly in `skills/<name>/` with a matching `name` in `SKILL.md` and an `agents/openai.yaml`. Use lowercase letters and digits separated by single hyphens, up to 64 characters. No engine prefix or registration step is required. Keep one flat directory per skill so sibling paths resolve the same way after installation. An empty pack or a visible category folder without its own `SKILL.md` fails validation and installation.

Open each `description` with one sentence of at most 160 characters. Name the moments that should select the skill and the nearest exclusion. Some hosts show only the first 160 characters and cut the rest at a word. Put further details after it. The validator checks the length of the opening sentence.

In `SKILL.md`, use inline code such as `$router` or a link to `../router/SKILL.md` for an explicit sibling. Prefer `../router/references/routing.md`, `../router/scripts/check.py` or `../router/assets/template/` for resources. Paths starting with `../` or `skills/` catch missing siblings. Directory links such as `../router/assets/` must point to a directory. An unqualified path like `my-game/scripts/player.gd` is checked only if `my-game` is a skill in the pack.

For filenames with spaces or Unicode characters, use inline code such as `../router/assets/얼음 골렘.png`. In Markdown, use angle brackets or encode spaces as `%20` in both inline links and reference definitions. For example, `[ice]( ../router/assets/ice%20giant.png )` and `[ice]: <../router/assets/ice giant.png>` target the same file. The validator checks the full filename and ignores URL queries and fragments in link destinations.

The validator checks bare names in inline code when their first hyphen-separated segment matches a family present in the pack. Names declared in the repository’s `package.json` or a skill’s `assets/*/package.json` may also appear as project names. An explicit `$name` always requires a matching skill. Fenced examples may contain arbitrary names, but explicit resource paths are checked there too.

`npm run check:scripts` discovers Bash, Python and JavaScript helpers under `scripts/` and `skills/`. Packaging tests keep the original Three.js skills and their required resources covered as more skills are added.

### Evaluating routing

Run `npm run eval:routing` for the offline checks. The [case suite](evals/routing.json) covers ordinary requests (`should`), easily confused targets or scopes (`near-miss`), ordered specialists (`combo`) and unrelated requests (`none`). The evaluator runs the bundled CLI on preclassified inputs and compares the intent, route and ordered skill list exactly. `npm run test:helpers` and the Game routing workflow on pull requests and pushes to main also exercise the grader.

If several games fit the request, the agent must choose `resolve` before calling the CLI, even when they share an engine and runtime. Mark these cases with `"input": null`. The offline check lists them separately and the blind batch grades them. For an identified project with an unknown engine or runtime, omit only the unknown fields from the input object.

To assess interpretation of the original prompts, export a blind batch, give only that JSON to an isolated agent without tools, then grade its JSON response:

```bash
npm run --silent eval:routing -- --prompts > requests.json
# Save the agent's response as decisions.json outside the skill pack.
npm run eval:routing -- --answers decisions.json
```

The response is an array of objects such as `{"id":"example","intent":"playtest","route":"qa","skills":["game-qa"]}`. Order within a skill list matters. Missing, duplicate, extra or mismatched decisions fail the run. Use `--answers -` to read from stdin. Keep batches and responses outside version control. Record the tested revision, model and settings when comparing runs.

The offline check tests routing policy on supplied facts. The blind batch includes the actual skill instructions, so it measures application after loading. Neither checks automatic host selection, project inspection or gameplay. The evaluation commands never contact a model or a paid provider.

### Evaluating playable results

Use [gameplay evaluations](evals/gameplay/README.md) to replay submissions independently of routing. Run `npm run --silent eval:gameplay -- --prompts` for the public requests. Night Ferry and the Three.js relay starter have positive and negative controls in CI. A third case accepts a local Flame Dodge production build without distributing the project. The evaluator produces game-qa evidence per target. Compare the requested improvements separately using the review questions and paired runs.

### Running checks

Validate this workflow repository:

```bash
npm install
npm run check:scripts
npm run validate:skills
npm run test:helpers
```

The Godot engine tests run when `GODOT_BIN` points to an absolute Godot 4 executable and a display is available. Without the variable, only the engine-dependent tests are skipped. CI verifies the downloaded Linux archives and runs both headless and rendered tests under Xvfb on Godot 4.0.4, 4.5.1 and 4.7. The editor probe's selection checks run offline. Live MCP testing requires a separate editor session. To run locally on Linux with Xvfb installed, use `GODOT_BIN=/absolute/path/to/godot xvfb-run -a python3 -B -m unittest -v scripts.tests.test_godot`.

Check a newly generated Three.js scaffold outside the skills directory:

```bash
python3 skills/threejs-gameplay-systems/scripts/create_threejs_game.py ../my-threejs-game
cd ../my-threejs-game
npm ci
npm run test:rules
npx playwright install --no-shell chromium
npm run verify:visual
npm run verify:release
```

`test:rules` needs no browser. The browser tests copy the project when they start and run entirely in that copy, so you can keep editing during a run. `verify:visual` uses port 5189, so the development server on port 5188 can stay open. Run a single browser test with `npm test -- tests/game.spec.ts`. The copy is a new folder in `.test-runs/`, named at the end of the run. It stays there as it was tested, with its build, results and new baselines. With the starter's settings, nothing else in the project is written to. Delete old runs when you no longer need them. `verify:release` builds the game, starts a fresh Vite preview on port 4188 and checks rendering and player input in desktop and mobile Chromium. It fails if the preview port is occupied. Inspect the per-project `canvas.json`, `canvas.png` and `after-pickup.png` in that run's `test-results/`. The build it tested is in that run's `build.outDir`, `dist/` by default. Adapt the sample pickup check to the game's objective. Server-backed games also need their production runtime and API checks.

The [manifest reference](skills/threejs-game-director/references/evidence-manifest.md) documents capture paths and the state-hook contract. The [workflow evaluation scenarios](skills/threejs-game-director/references/workflow-evaluations.md) compare observable behavior with fixed prompts, seeds, environments, and model settings. Helper tests use mocked provider responses without spending credits; passing them is not a claim of improved visual quality.

The shared orchestration policy incorporates [OpenAI's model guidance](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6-astra) on instruction conflicts, delegation, momentum, and proportionate checks. [Native async tools](https://developers.openai.com/api/docs/guides/async-tool-calling) and [steering](https://developers.openai.com/api/docs/guides/steering) remain hosting-application capabilities, not requirements of this pack.

## Demos

These games come from the original Three.js project by Majid Manzarpour. For runnable examples in this pack, see the [starter projects](#starter-projects).

| Game | Video | Play |
| --- | --- | --- |
| Kurohana | [Watch on X](https://x.com/majidmanzarpour/status/2130851204565483679) | [kuro-hana.netlify.app](https://kuro-hana.netlify.app) |
| Neon Ridge Drift | [Watch on X](https://x.com/majidmanzarpour/status/2064565389036540327) | [ridgedrift.netlify.app](https://ridgedrift.netlify.app) |
| Championship Snooker Arena | [Watch on X](https://x.com/majidmanzarpour/status/2064673249129071096) | [snookerarena.netlify.app](https://snookerarena.netlify.app) |
| Starship Dogfight | [Watch on X](https://x.com/majidmanzarpour/status/2065065340510281888) | [starshipdogfight.netlify.app](https://starshipdogfight.netlify.app) |
| Tide Singer | [Watch on X](https://x.com/majidmanzarpour/status/2065570428723007555) | [tidesinger.netlify.app](https://tidesinger.netlify.app) |
| Ripcore | [Watch on X](https://x.com/majidmanzarpour/status/2066687620709544070) | [ripcore.netlify.app](https://ripcore.netlify.app) |

## License

Playable Game Skills is maintained by [22nsuk](https://github.com/22nsuk) as an independent project. It grew from [Three.js Game Skills](https://github.com/majidmanzarpour/threejs-game-skills) by [Majid Manzarpour](https://x.com/majidmanzarpour). The [previous fork](https://github.com/22nsuk/threejs-game-skills) preserves the original review discussions. See the [project history](CHANGELOG.md) for the work that introduced the shared workflows and Godot support.

MIT. See [LICENSE](LICENSE).
