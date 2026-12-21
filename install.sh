#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: ./install.sh [--codex] [--claude] [--antigravity] [--all] [--agents] [--force] [--prune-managed]

Installs the game skills from ./skills into local agent skill directories.

Recommended:
  ./install.sh --codex
  ./install.sh --claude
  ./install.sh --antigravity
  ./install.sh --all

Targets:
  --codex        Install into ${CODEX_HOME:-$HOME/.codex}/skills
  --claude       Install into ${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}
  --antigravity  Install into ${ANTIGRAVITY_SKILLS_DIR:-$HOME/.gemini/config/skills}
  --all          Install into Codex and Claude

Advanced:
  --agents  Install into ${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}
            Only use this for agent surfaces that read .agents/skills without
            also reading Codex or Claude skills, otherwise skills can duplicate.

Options:
  --force          Replace same-named skills in the target directory
  --prune-managed  Remove stale skills recorded in this repo's managed manifest
USAGE
}

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_dir="$script_dir/skills"
codex="false"
claude="false"
antigravity="false"
agents="false"
force="false"
prune="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --codex)
      codex="true"
      shift
      ;;
    --claude)
      claude="true"
      shift
      ;;
    --antigravity)
      antigravity="true"
      shift
      ;;
    --all)
      codex="true"
      claude="true"
      shift
      ;;
    --agents)
      agents="true"
      shift
      ;;
    --force)
      force="true"
      shift
      ;;
    --prune-managed)
      prune="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      usage
      exit 1
      ;;
  esac
done

if [[ "$codex" != "true" && "$claude" != "true" && "$antigravity" != "true" && "$agents" != "true" ]]; then
  usage
  exit 1
fi

if [[ ! -d "$source_dir" ]]; then
  echo "Source skills directory not found: $source_dir" >&2
  exit 1
fi

valid_skill_name() {
  local LC_ALL=C
  [[ ${#1} -le 64 && "$1" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]
}

# Discover the entire flat pack before touching any installation.
skill_names=()
for skill in "$source_dir"/*; do
  [[ -d "$skill" ]] || continue
  name="${skill##*/}"
  if ! valid_skill_name "$name" || [[ ! -f "$skill/SKILL.md" ]]; then
    echo "Expected skills/<skill-name>/SKILL.md, found: $skill" >&2
    exit 1
  fi
  skill_names+=("$name")
done
if [[ ${#skill_names[@]} -eq 0 ]]; then
  echo "No skills found under: $source_dir" >&2
  exit 1
fi

# Only walk private staging trees. Fix inaccessible directories before
# descending, without following links or changing regular files.
prepare_stage_dirs() {
  find "$1" -type d ! -perm -700 -exec chmod u+rwx {} \;
}

copy_skill() {
  local source="$1"
  local dest="$2"
  local filter_after_copy=false

  if command -v rsync >/dev/null 2>&1; then
    # A receiver can outlive a failed copy. It only writes to private staging
    # and must not keep the target locked after the installer exits.
    rsync -a \
      --exclude '.DS_Store' \
      --exclude '__pycache__/' \
      --exclude 'node_modules/' \
      --exclude 'dist/' \
      --exclude 'artifacts/' \
      --exclude 'test-results/' \
      --exclude 'playwright-report/' \
      --exclude 'coverage/' \
      "$source"/ "$dest"/ 9<&-
  else
    cp -R "$source"/. "$dest"/
    filter_after_copy=true
  fi

  prepare_stage_dirs "$dest"
  if [[ "$filter_after_copy" == true ]]; then
    find "$dest" \( \
      -name '.DS_Store' -o \
      -name '__pycache__' -o \
      -name 'node_modules' -o \
      -name 'dist' -o \
      -name 'artifacts' -o \
      -name 'test-results' -o \
      -name 'playwright-report' -o \
      -name 'coverage' \
      \) -prune -exec rm -rf {} +
  fi
}

# Hold the directory open in the per-target subshell. Locking the manifest
# itself would stop protecting it as soon as publish_manifest replaces it.
lock_target() {
  exec 9<"$1" || return 1
  if command -v flock >/dev/null 2>&1; then
    flock -n 9
  elif command -v perl >/dev/null 2>&1; then
    # Git Bash and macOS commonly provide Perl without the flock command.
    perl -MFcntl=:flock -e 'flock(STDIN, LOCK_EX | LOCK_NB) or die "flock: $!\n"' <&9
  else
    echo "Installation requires flock or Perl with flock support" >&2
    return 1
  fi
}

# The working list can be empty, including after pruning. Keep the same
# line-oriented representation on disk and in staging, even on Bash 3.2.
publish_manifest() {
  local stage="$1" manifest="$2"
  LC_ALL=C sort -u "$stage/names" > "$stage/manifest"
  mv -f "$stage/manifest" "$manifest"
}

# Remove all occurrences of a validated name before freeing its path. A later
# install must never inherit authority to prune whatever occupies it next.
forget_skill() {
  local stage="$1" manifest="$2" name="$3"
  sed "/^$name\$/d" "$stage/names" > "$stage/kept"
  mv "$stage/kept" "$stage/names"
  publish_manifest "$stage" "$manifest"
}

# Mark every managed candidate before enabling recovery. During replacement,
# either the original or the staged copy may be at the public path on restart.
begin_change() {
  local manifest="$1" name="$2" dir cleanup pending
  shift 2
  cleanup="$(mktemp -d "$manifest.cleanup.$name.XXXXXXXX")" || return 1
  pending="$manifest.pending.$name.${cleanup##*.}"
  for dir in "$@"; do
    mkdir "$dir/${pending##*/}" || return 1
  done
  mv "$cleanup" "$pending" || return 1
  printf '%s\n' "$pending"
}

has_marker() {
  local dest="$1" marker="$1/${2##*/}"
  [[ -d "$dest" && ! -L "$dest" && -d "$marker" && ! -L "$marker" ]]
}

finish_change() {
  local stage="$1" manifest="$2" pending="$3" dest="$4" phase="$5"
  local cleanup="$manifest.cleanup.${pending#"$manifest.pending."}"
  if [[ "$phase" == cleanup ]]; then
    # The manifest is authoritative during setup and after commit.
    if has_marker "$dest" "$pending"; then
      rmdir "$dest/${pending##*/}"
    fi
  elif has_marker "$dest" "$pending"; then
    printf '%s\n' "${dest##*/}" >> "$stage/names"
    publish_manifest "$stage" "$manifest"
    mv "$pending" "$cleanup"
    rmdir "$dest/${pending##*/}"
  elif [[ "$phase" == pending ]]; then
    forget_skill "$stage" "$manifest" "${dest##*/}"
    rmdir "$pending"
    return
  else
    echo "Cannot verify installed skill: $dest" >&2
    return 1
  fi
  rmdir "$cleanup"
}

install_skills() (
  local target="$1"
  local label="$2"
  # Stable package identifier shared with earlier installations.
  local manifest="$target/.threejs-game-skills-managed"
  local name dest stage pending entry record phase

  mkdir -p "$target"
  if [[ "$target" -ef "$source_dir" ]]; then
    echo "Cannot install into the source skills directory" >&2
    return 1
  fi
  if ! lock_target "$target"; then
    echo "Cannot lock $target. Check for another installation and retry." >&2
    return 1
  fi
  echo "Installing game skills for $label -> $target"

  if [[ -L "$manifest" || ( -e "$manifest" && ! -f "$manifest" ) ]]; then
    echo "Expected a regular managed manifest: $manifest" >&2
    return 1
  fi
  stage="$(mktemp -d "$target/.install.XXXXXXXX")"
  # Replaced, pruned and partially copied trees can also be read-only.
  trap 'prepare_stage_dirs "$stage"; rm -rf "$stage"' EXIT
  : > "$stage/names"
  if [[ -f "$manifest" ]]; then
    while IFS= read -r name || [[ -n "$name" ]]; do
      name="${name%$'\r'}"
      valid_skill_name "$name" || continue
      dest="$target/$name"
      [[ -d "$dest" && ! -L "$dest" ]] || continue
      printf '%s\n' "$name" >> "$stage/names"
    done < "$manifest"
  fi

  # Recover before checking for collisions, even for skills no longer shipped.
  for record in "$manifest".cleanup.* "$manifest".pending.*; do
    [[ -d "$record" && ! -L "$record" ]] || continue
    entry="${record#"$manifest."}"
    phase="${entry%%.*}"
    entry="${entry#*.}"
    [[ "$entry" =~ ^([a-z0-9-]+)\.[a-zA-Z0-9]{8}$ ]] || continue
    name="${BASH_REMATCH[1]}"
    valid_skill_name "$name" || continue
    finish_change "$stage" "$manifest" "$manifest.pending.$entry" "$target/$name" "$phase"
  done

  for name in "${skill_names[@]}"; do
    dest="$target/$name"

    if [[ ( -e "$dest" || -L "$dest" ) && "$force" != "true" ]]; then
      echo "Skipping existing skill: $dest"
      continue
    fi

    # A partial copy at the final path would be skipped on the next run.
    mkdir "$stage/skill"
    copy_skill "$source_dir/$name" "$stage/skill"
    if [[ -d "$dest" && ! -L "$dest" ]] && grep -Fxq "$name" "$stage/names"; then
      pending="$(begin_change "$manifest" "$name" "$stage/skill" "$dest")"
    else
      pending="$(begin_change "$manifest" "$name" "$stage/skill")"
    fi
    if [[ "$force" == "true" && ( -e "$dest" || -L "$dest" ) ]]; then
      mv "$dest" "$stage/removed-$name"
    fi
    mv "$stage/skill" "$dest"
    finish_change "$stage" "$manifest" "$pending" "$dest" install
    echo "Installed $name -> $dest"
  done

  # Snapshot validated names before the per-skill updates change the working list.
  if [[ "$prune" == "true" ]]; then
    LC_ALL=C sort -u "$stage/names" > "$stage/candidates"
    while IFS= read -r name; do
      [[ " ${skill_names[*]} " != *" $name "* ]] || continue
      dest="$target/$name"
      [[ -d "$dest" && ! -L "$dest" ]] || continue
      pending="$(begin_change "$manifest" "$name" "$dest")"
      forget_skill "$stage" "$manifest" "$name"
      if ! has_marker "$dest" "$pending"; then
        echo "Cannot verify skill for pruning: $dest" >&2
        return 1
      fi
      mv "$dest" "$stage/removed-$name"
      rmdir "$pending"
      echo "Pruned stale managed skill: $dest"
    done < "$stage/candidates"
  fi
  publish_manifest "$stage" "$manifest"
)

if [[ "$codex" == "true" ]]; then
  install_skills "${CODEX_HOME:-$HOME/.codex}/skills" "Codex"
fi

if [[ "$claude" == "true" ]]; then
  install_skills "${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}" "Claude"
fi

if [[ "$antigravity" == "true" ]]; then
  install_skills "${ANTIGRAVITY_SKILLS_DIR:-$HOME/.gemini/config/skills}" "Antigravity"
fi

if [[ "$agents" == "true" ]]; then
  echo "Warning: --agents can duplicate skills in Codex if Codex also reads ~/.agents/skills." >&2
  install_skills "${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}" ".agents"
fi
