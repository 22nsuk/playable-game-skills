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

# Everything one change leaves in the target ends in "<name>.<id>".
valid_entry() {
  local LC_ALL=C
  [[ "$1" =~ ^[a-z0-9-]+\.[a-zA-Z0-9]{8}$ ]] && valid_skill_name "${1%.*}"
}

exists() {
  [[ -e "$1" || -L "$1" ]]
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

# The working lists can be empty, including after pruning. Keep the same
# line-oriented representation on disk and in staging, even on Bash 3.2.
publish() {
  LC_ALL=C sort -u "$1" > "$1.sorted"
  mv -f "$1.sorted" "$2"
}

# Remove all occurrences of a validated name before freeing its path. A later
# install must never inherit authority to prune whatever occupies it next.
forget_skill() {
  local stage="$1" manifest="$2" name="$3"
  sed "/^$name\$/d" "$stage/names" > "$stage/kept"
  mv "$stage/kept" "$stage/names"
  publish "$stage/names" "$manifest"
}

# Ids live beside the manifest because older installers rewrite it with names only.
id_file=".threejs-game-skills-managed.id"

has_id() {
  local file="$1/$id_file" id=""
  [[ -d "$1" && ! -L "$1" && -f "$file" && ! -L "$file" ]] || return 1
  IFS= read -r id < "$file" || true
  [[ "${id%$'\r'}" == "$2" ]]
}

# Replace the id recorded for a name, or drop it when none is given.
record_id() {
  local stage="$1" manifest="$2" name="$3" id="${4:-}"
  sed "/^$name /d" "$stage/ids" > "$stage/kept"
  [[ -z "$id" ]] || printf '%s %s\n' "$name" "$id" >> "$stage/kept"
  mv "$stage/kept" "$stage/ids"
  publish "$stage/ids" "$manifest.ids"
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

# Other programs can put files into a marker, such as .DS_Store.
remove_marker() {
  rmdir "$1" || echo "Leaving this marker and its contents in place." >&2
}

clear_marker() {
  if has_marker "$1" "$2"; then
    remove_marker "$1/${2##*/}"
  fi
}

# True when the first file holds the start, or all, of the second one.
part() {
  [[ ! -s "$1" ]] || head -c "$(($(wc -c < "$1")))" "$2" | cmp -s "$1" -
}

# A killed copy can cut a file short. Any other difference is an edit.
not_cut() {
  part "$1" "$2" || ! part "$2" "$1"
}

# Succeeds when the second folder has every entry of the first, and every file
# passes the test. What cannot be read counts as present. Further arguments
# select entries with find.
has_all() {
  local test="$1" a="$2" b="$3" from to
  shift 3
  [[ -d "$a" && ! -L "$a" && -d "$b" && ! -L "$b" ]] || return 1
  find "$a" "$@" -print0 2>/dev/null | while IFS= read -r -d '' from; do
    to="$b${from#"$a"}"
    if [[ -L "$from" ]]; then
      [[ -L "$to" && "$(readlink "$from")" == "$(readlink "$to")" ]]
    elif [[ -d "$from" ]]; then
      [[ -d "$to" && ! -L "$to" ]]
    elif [[ -f "$from" ]]; then
      [[ -f "$to" && ! -L "$to" ]] && "$test" "$from" "$to"
    else
      [[ -e "$to" && ! -d "$to" && ! -f "$to" ]]
    fi || exit 1
  done
  return "${PIPESTATUS[1]}"
}

# The name of the staged copy tells which folder was moving: "skill" while the
# old one leaves or returns, "new" once only the new one can arrive.
staged_copy() {
  local manifest="$1" entry="$2" staged
  for staged in "${manifest%/*}"/.install.*/new "${manifest%/*}"/.install.*/skill; do
    if has_id "$staged" "${entry##*.}"; then
      printf '%s\n' "$staged"
      return
    fi
  done
}

# Where mv has to copy, a kill or an error leaves a folder at both paths. The
# source is deleted last, so one of them is whole. Print the path of the other.
unfinished() {
  local manifest="$1" entry="$2" staged
  local dest="${manifest%/*}/${entry%.*}" previous="$manifest.previous.$entry"
  local pending="$manifest.pending.$entry"
  exists "$dest" || return 0
  staged="$(staged_copy "$manifest" "$entry")"
  if has_id "$dest" "${entry##*.}"; then
    [[ -z "$staged" ]] || has_all not_cut "$staged" "$dest" || printf '%s\n' "$dest"
  elif [[ "$staged" == */new ]]; then
    if has_marker "$dest" "$pending"; then
      printf '%s\n' "$dest"
    elif ! has_all not_cut "$staged" "$dest" ! -name "${manifest##*/}*"; then
      if has_all part "$dest" "$staged"; then
        printf '%s\n' "$dest"
      else
        echo "An interrupted run may have left this folder incomplete. Check it: $dest" >&2
      fi
    fi
  elif has_all not_cut "$previous" "$dest"; then
    # Without a pending change, only an exact part proves to be no backup.
    if exists "$pending" || has_all part "$previous" "$dest"; then
      printf '%s\n' "$previous"
    fi
  elif exists "$previous"; then
    if has_all part "$dest" "$previous"; then
      printf '%s\n' "$dest"
    elif exists "$pending"; then
      echo "An interrupted run may have left this folder incomplete. Check it: $dest" >&2
    fi
  fi
}

# Does nothing while something is at the path.
restore_previous() {
  local manifest="$1" entry="$2" staged
  local previous="$manifest.previous.$entry" dest="${manifest%/*}/${entry%.*}"
  if exists "$previous" && ! exists "$dest"; then
    staged="$(staged_copy "$manifest" "$entry")"
    [[ "$staged" != */new ]] || mv "$staged" "${staged%/*}/skill" || return 1
    mv "$previous" "$dest" || return 1
    echo "Restored previous skill: $dest" >&2
  fi
}

recover() {
  local manifest="$1" entry="$2" path aside
  path="$(unfinished "$manifest" "$entry")"
  if [[ -n "$path" ]]; then
    aside="$(mktemp -d "${manifest%/*}/.install.XXXXXXXX")" || return 1
    mv "$path" "$aside/unfinished" || return 1
    echo "Moved an unfinished copy of ${manifest%/*}/${entry%.*} to: $aside/unfinished" >&2
  fi
  restore_previous "$manifest" "$entry"
}

report_previous() {
  local manifest="$1" entry="$2"
  local previous="$manifest.previous.$entry"
  exists "$previous" || return 0
  echo "Previous contents of ${manifest%/*}/${entry%.*} are kept at: $previous" >&2
  echo "Move or delete that folder after checking it." >&2
}

finish_change() {
  local stage="$1" manifest="$2" pending="$3" dest="$4" phase="$5"
  local entry="${pending#"$manifest.pending."}"
  local cleanup="$manifest.cleanup.$entry" previous="$manifest.previous.$entry"
  if [[ "$phase" == pending ]]; then
    recover "$manifest" "$entry"
  fi
  if [[ "$phase" == pending || "$phase" == install ]]; then
    # Where mv has to copy, an interrupted original can be at both paths. Its
    # marker then proves nothing about the replacement.
    if has_marker "$dest" "$pending" && { has_id "$dest" "${entry##*.}" || ! exists "$previous"; }; then
      if has_id "$dest" "${entry##*.}"; then
        # Keep the old id as well. Until the commit, its folder can still return.
        printf '%s %s\n' "${dest##*/}" "${entry##*.}" >> "$stage/ids"
        publish "$stage/ids" "$manifest.ids"
      fi
      printf '%s\n' "${dest##*/}" >> "$stage/names"
      publish "$stage/names" "$manifest"
      mv "$pending" "$cleanup"
    elif [[ "$phase" == pending ]]; then
      forget_skill "$stage" "$manifest" "${dest##*/}"
      clear_marker "$dest" "$pending"
      # If it cannot be removed, it must not be taken for a later change.
      mv "$pending" "$manifest.leftover.$entry"
      remove_marker "$manifest.leftover.$entry"
      return
    else
      echo "Cannot verify installed skill: $dest" >&2
      return 1
    fi
  fi

  # The manifest is authoritative during setup and after commit.
  if [[ "$phase" == install || "$phase" == prune ]] && exists "$previous"; then
    # Only the run that set this folder aside knows that nobody has used it since.
    prepare_stage_dirs "$previous"
    mv "$previous" "$stage/previous.$entry"
  fi
  clear_marker "$dest" "$pending"
  # The record keeps later runs from restoring a folder that was meant to go.
  if ! exists "$previous" && ! has_marker "$dest" "$pending"; then
    remove_marker "$cleanup"
  fi
}

# Best effort. After a kill, the next run recovers from the same records.
leave() {
  local stage="$1" manifest="$2" entry="$3"
  local dest="${manifest%/*}/${entry%.*}"
  set +e
  trap '' HUP INT PIPE TERM
  if [[ -n "$entry" ]]; then
    if [[ -d "$manifest.pending.$entry" ]]; then
      # If a move fails, the next run needs the staging directory to judge it.
      recover "$manifest" "$entry" || stage=""
      # Only this run can know that nobody has edited the new copy yet.
      if [[ -n "$stage" ]] && exists "$manifest.previous.$entry" && has_id "$dest" "${entry##*.}"; then
        mv "$dest" "$stage/new" && restore_previous "$manifest" "$entry" || stage=""
      fi
    fi
    report_previous "$manifest" "$entry"
  fi
  if [[ -n "$stage" ]]; then
    prepare_stage_dirs "$stage"
    rm -rf "$stage"
  fi
}

install_skills() (
  local target="$1"
  local label="$2"
  # Stable package identifier shared with earlier installations.
  local manifest="$target/.threejs-game-skills-managed"
  local name id dest stage pending entry record phase file recorded change=""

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

  for file in "$manifest" "$manifest.ids"; do
    if [[ -L "$file" || ( -e "$file" && ! -f "$file" ) ]]; then
      echo "Expected a regular managed manifest: $file" >&2
      return 1
    fi
  done
  stage="$(mktemp -d "$target/.install.XXXXXXXX")"
  # Replaced, pruned and partially copied trees can also be read-only.
  trap 'leave "$stage" "$manifest" "$change"' EXIT
  # A handler also lets a running mv finish before the paths are inspected.
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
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
  : > "$stage/ids"
  if [[ -f "$manifest.ids" ]]; then
    while read -r name id || [[ -n "$name" ]]; do
      id="${id%$'\r'}"
      valid_entry "$name.$id" || continue
      printf '%s %s\n' "$name" "$id" >> "$stage/ids"
    done < "$manifest.ids"
  fi

  # Recover before checking for collisions, even for skills no longer shipped.
  # Pending changes come before older folders that still wait for their path.
  for record in "$manifest".cleanup.* "$manifest".pending.* "$manifest".previous.* "$manifest".leftover.*; do
    entry="${record#"$manifest."}"
    phase="${entry%%.*}"
    entry="${entry#*.}"
    valid_entry "$entry" || continue
    pending="$manifest.pending.$entry"
    dest="$target/${entry%.*}"
    if [[ "$phase" == previous ]]; then
      if ! exists "$manifest.cleanup.$entry"; then
        recover "$manifest" "$entry"
        clear_marker "$dest" "$pending"
      fi
      report_previous "$manifest" "$entry"
    elif [[ ! -d "$record" || -L "$record" ]]; then
      continue
    elif [[ "$phase" == leftover ]]; then
      remove_marker "$record"
    else
      finish_change "$stage" "$manifest" "$pending" "$dest" "$phase"
    fi
  done

  # A recorded name gives no authority over a folder that took its place.
  LC_ALL=C sort -u "$stage/names" > "$stage/candidates"
  : > "$stage/verified"
  while IFS= read -r name; do
    dest="$target/$name"
    recorded=""
    while read -r entry id; do
      [[ "$entry" == "$name" ]] || continue
      recorded="other"
      if has_id "$dest" "$id"; then
        recorded="this"
        printf '%s %s\n' "$name" "$id" >> "$stage/verified"
        break
      fi
    done < "$stage/ids"
    if [[ "$recorded" == other ]]; then
      echo "No longer managing $dest: it is not the folder this installer recorded"
      forget_skill "$stage" "$manifest" "$name"
    fi
  done < "$stage/candidates"
  mv "$stage/verified" "$stage/ids"

  for name in "${skill_names[@]}"; do
    dest="$target/$name"

    if exists "$dest" && [[ "$force" != "true" ]]; then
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
    change="${pending#"$manifest.pending."}"
    # The source can be a copy of an installed skill and carry its old id.
    rm -rf "$stage/skill/$id_file"
    printf '%s\n' "${change##*.}" > "$stage/skill/$id_file"
    if [[ "$force" == "true" ]] && exists "$dest"; then
      mv "$dest" "$manifest.previous.$change"
    fi
    mv "$stage/skill" "$stage/new"
    mv "$stage/new" "$dest"
    finish_change "$stage" "$manifest" "$pending" "$dest" install
    record_id "$stage" "$manifest" "$name" "${change##*.}"
    echo "Installed $name -> $dest"
  done

  # Snapshot validated names before the per-skill updates change the working list.
  if [[ "$prune" == "true" ]]; then
    LC_ALL=C sort -u "$stage/names" > "$stage/candidates"
    while IFS= read -r name; do
      [[ " ${skill_names[*]} " != *" $name "* ]] || continue
      dest="$target/$name"
      [[ -d "$dest" && ! -L "$dest" ]] || continue
      id="$(sed -n "s/^$name //p" "$stage/ids")"
      if [[ -z "$id" ]]; then
        echo "Keeping unverified skill: $dest (an earlier installer recorded only its name; delete it yourself if unwanted)"
        continue
      fi
      pending="$(begin_change "$manifest" "$name" "$dest")"
      change="${pending#"$manifest.pending."}"
      forget_skill "$stage" "$manifest" "$name"
      mv "$dest" "$manifest.previous.$change"
      # Checking after the move leaves no time to swap the folder.
      if ! has_id "$manifest.previous.$change" "$id"; then
        echo "Cannot verify skill for pruning: $dest" >&2
        return 1
      fi
      mv "$pending" "$manifest.cleanup.$change"
      finish_change "$stage" "$manifest" "$pending" "$dest" prune
      record_id "$stage" "$manifest" "$name"
      echo "Pruned stale managed skill: $dest"
    done < "$stage/candidates"
  fi
  publish "$stage/names" "$manifest"
  if [[ -s "$stage/ids" || -f "$manifest.ids" ]]; then
    publish "$stage/ids" "$manifest.ids"
  fi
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
