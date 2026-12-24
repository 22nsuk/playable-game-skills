# Moving to Playable Game Skills

The maintained repository is [22nsuk/playable-game-skills](https://github.com/22nsuk/playable-game-skills). The [previous fork](https://github.com/22nsuk/threejs-game-skills) keeps the previous pull requests and review discussions. This is a separate repository. Old URLs still point to the old project.

The migration preserves the history through [the last shared main commit](https://github.com/22nsuk/playable-game-skills/commit/94bfc8ecaa5d0e3a682cf20b0ce720ad2c546215), all 18 skill names and the files under `skills/` at that point. Your prompts and game projects can stay as they are. Switch the source **using your original installation method**. Back up any edited skills and check for unrelated folders with matching names before replacing files.

## Skills CLI

Run `skills add` with the new source, using the same agent, scope and skill selection as before. For example, for a global Codex installation of the full pack, after reviewing local changes, run

```bash
npx skills add 22nsuk/playable-game-skills --skill '*' -a codex -g -y
npx skills check -g --source 22nsuk/playable-game-skills
```

- Substitute `claude-code` or `antigravity` for the matching agent. For a subset, replace `'*'` with the names you originally installed. Preserve your copy or symlink choice.
- For a project installation run the commands in that project with `-p` instead of `-g`. Review the changes in `skills-lock.json` before committing it. Each migrated entry should point to `22nsuk/playable-game-skills`. Check that a fresh install can restore it.
- For future updates use `npx skills update -g --source 22nsuk/playable-game-skills` or the corresponding project command with `-p`. Updating only the old source will keep following the old repository. Do not remove same-named skills after switching sources.
- The check and update examples use Skills CLI 1.12.2. Older clients may have different options. Check `npx skills --help`.

To test a project lock without touching installed skills, copy only the migrated `skills-lock.json` into an empty test project. Run the following there, keeping the agent selection appropriate for your project. The frozen restore uses the recorded commit.

```bash
npx skills install --frozen-lockfile -a codex claude-code antigravity
```

## Git checkout and Bash installer

Check `git status` and `git remote -v` first. If the working tree is clean, `origin` points to the previous fork and your local `main` ends at or before the shared commit, run

```bash
git switch main
git remote set-url origin https://github.com/22nsuk/playable-game-skills.git
git fetch origin
git merge --ff-only origin/main
```

If you already pulled the old repository's move notice, have local commits, or cannot fast-forward, preserve that checkout. Clone the new repository into a separate, unused directory and review any local changes before porting them. The checkout directory name itself does not affect installation.

Run the same installer option you used originally. For example, `./install.sh --codex` adds missing skills and skips existing folders. It does not refresh their contents. After reviewing all same-named folders, `./install.sh --codex --force` replaces them, including unmanaged ones. Use the matching target for other agents. `--all` covers Codex and Claude Code only.

Keep `.threejs-game-skills-managed`, `.threejs-game-skills-managed.ids`, the `.threejs-game-skills-managed.id` file inside each skill, and any pending, cleanup or previous folders in place. They identify earlier installations for recovery and pruning. An installation made before ids existed keeps working. Pruning leaves its retired skills in place and names them, so you can delete them yourself. No rename, purge or `--prune-managed` is needed for this move. The [installer notes](README.md#install) describe recovery and locking.

## Check the result

Confirm that your agent can find `game-router` and the engine skills you chose. For a full checkout, `python3 -B scripts/validate_skills.py skills` checks the pack. An example routing check is

```bash
python3 skills/game-router/scripts/route.py --intent build --engine godot4-gdscript --runtime native
```

Expect the Godot route with `game-director` followed by `godot4-gdscript`. This confirms the routing policy only. Test actual games on their intended runtimes.
