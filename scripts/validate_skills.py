#!/usr/bin/env python3
"""Self-contained validator for game skill folders.

Checks SKILL.md frontmatter parity with skill-creator's quick_validate.py,
verifies agents/openai.yaml metadata, validates local reference/script paths,
and ensures sibling skill references resolve inside the pack.
"""

from __future__ import annotations

import json
import re
import string
import sys
from collections.abc import Iterator
from itertools import chain
from pathlib import Path
from typing import Any
from urllib.parse import unquote

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - stdlib fallback when PyYAML is absent
    yaml = None

MAX_SKILL_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
# Some hosts list only about this much of each description.
MAX_SUMMARY_LENGTH = 160
ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
REQUIRED_OPENAI_INTERFACE_KEYS = ("display_name", "short_description", "default_prompt")

RESOURCE_DIRS = ("references", "scripts", "assets")
SCRIPT_ARGUMENTS = re.compile(r"(\.(?:py|sh|[cm]?js))\s+.*")
INLINE_SKILL_NAME = re.compile(r"`(\$?)([a-z0-9][a-z0-9-]*)`")
LINK_START = re.compile(
    r"""
    (?: \]\(                                  # inline link or image
      | (?P<definition>
          ^[ \t>]*(?:(?:[-+*]|\d+[.)])[ \t]+)?  # optional quote or list marker
          \[(?:\\.|[^\[\]\\])+\]:
        )
    )
    [ \t]*(?:\n[ \t]*)?(?P<angle><)?
    """,
    re.MULTILINE | re.VERBOSE,
)
# A parenthesized title ends the link, unlike the parentheses in "golem (blue).png".
INLINE_TITLE = re.compile(r"""["']|\((?:\\.|[^()\\\n])*\)[ \t]*(?=\)|\n|\Z)""")
MARKDOWN_ESCAPE = re.compile(rf"\\([{re.escape(string.punctuation)}])")
SIBLING_PREFIX = re.compile(
    r"(\.\./|skills/)?([a-z0-9][a-z0-9-]*)/"
    rf"(?=SKILL\.md|(?:{'|'.join(RESOURCE_DIRS)})(?![\w.-]))"
)
LITERAL_PREFIX = re.compile(r"(?<![\w./:-])(?:\.\.?/)*(?:" + SIBLING_PREFIX.pattern + r"|(?:references|scripts)/)")
EXTERNAL_LINK = re.compile(r"[a-z][a-z0-9+.-]+:|//", re.IGNORECASE)
LINK_LABEL = r"\[((?:\\.|[^\[\]\\])*)\]"
REFERENCE_LINK = re.compile(rf"{LINK_LABEL}(?:{LINK_LABEL})?(?!\()")
BLOCK_SCALAR = re.compile(r"[|>][-+]?(?:\s+#.*)?")
QUOTED_SCALAR = re.compile(r"""("(?:\\.|[^"\\])*"|'(?:''|[^'])*')[ \t]*(?:\#[^\n]*)?(?=\n|\Z)""", re.DOTALL)
DOCUMENT_START = re.compile(r"---(?:\s+#.*|\s*)")
DOCUMENT_END = re.compile(r"\.\.\.(?:\s+#.*|\s*)")
MAPPING_KEY = re.compile(r"""(?:"[^"]*"|'[^']*'|[^\s'"][^:]*):(?:\s|$)""")
LIST_ITEM = re.compile(r"\s*-(?:\s|$)")
LIST_VALUE = re.compile(rf"\s*(?:-\s+)*(?:{MAPPING_KEY.pattern}\s*)?(.*)")


def _fold(lines: list[str]) -> str:
    """Join lines as YAML does: a break becomes a space, and blank lines become breaks."""
    return re.sub(r"\n(\n*)", lambda breaks: breaks[1] or " ", "\n".join(lines))


def _indentation(line: str) -> int:
    return len(line) - len(line.lstrip())


def _parse_simple_yaml_mapping(text: str) -> dict[str, Any]:
    """Minimal fallback for indented mappings of strings when PyYAML is absent. Lists come back empty."""
    result: dict[str, Any] = {}
    parents = [(-1, result)]
    lines = text.lstrip("\ufeff").splitlines()
    position = 0

    def quoted(value: str, following: int) -> tuple[str, int]:
        """Return the quoted text and the line after it."""
        rest = "\n".join([value, *lines[following:]])
        match = QUOTED_SCALAR.match(rest)
        if not match:
            raise ValueError(f"Unterminated YAML string: {value!r}")
        return match[1][1:-1], following + rest.count("\n", 0, match.end())

    def next_content(index: int) -> int:
        while index < len(lines) and (not lines[index].strip() or lines[index].lstrip().startswith("#")):
            index += 1
        return index

    def nested(indent: int) -> Iterator[str]:
        nonlocal position
        while position < len(lines):
            line = lines[position]
            if line.strip() and _indentation(line) <= indent:
                return
            position += 1
            yield line

    start = next_content(0)
    if start < len(lines) and DOCUMENT_START.fullmatch(lines[start]):
        position = start + 1
    while (position := next_content(position)) < len(lines):
        raw_line = lines[position]
        position += 1
        line = raw_line.strip()
        if DOCUMENT_END.fullmatch(raw_line) and next_content(position) == len(lines):
            break
        if ":" not in line:
            raise ValueError(f"Unsupported YAML line without colon: {raw_line!r}")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        indent = _indentation(raw_line)
        while parents[-1][0] >= indent:
            parents.pop()
        mapping = parents[-1][1]
        if not value or value.startswith("#"):
            start = next_content(position)
            margin = _indentation(lines[start]) if start < len(lines) else -1
            if margin >= indent and LIST_ITEM.match(lines[start]):
                while start < len(lines) and (_indentation(lines[start]) > margin or (
                        _indentation(lines[start]) == margin and LIST_ITEM.match(lines[start]))):
                    value = LIST_VALUE.match(lines[start])[1]
                    start += 1
                    if value[:1] in ("'", '"'):
                        _, start = quoted(value, start)
                    start = next_content(start)
                mapping[key] = []
                position = start
                continue
            following = lines[start].strip() if margin > indent else ""
            if not following or MAPPING_KEY.match(re.split(r"\s#", following)[0]):
                child = {}
                mapping[key] = child
                parents.append((indent, child))
                continue
            value = following
            position = start + 1
        if BLOCK_SCALAR.fullmatch(value):
            block = list(nested(indent))
            margin = _indentation(next((line for line in block if line.strip()), ""))
            if any(line.strip() and _indentation(line) < margin for line in block):
                raise ValueError(f"Unsupported YAML indentation below {raw_line!r}")
            block = [line[margin:].rstrip() for line in block]
            value = (_fold(block) if value[0] == ">" else "\n".join(block)).strip()
        elif value[0] in ("'", '"'):
            value, position = quoted(value, position)
            value = _fold([line.strip() for line in value.split("\n")])
        else:
            parts: list[str] = []
            for part in chain([value], nested(indent)):
                part = part.strip()
                content = re.split(r"(?:^|\s)#", part, maxsplit=1)[0].rstrip()
                if value[0] in "|>" or (value[0] not in "[{" and re.search(r":(?:\s|$)", content)):
                    raise ValueError(f"Unsupported YAML value, quote it: {part!r}")
                parts.append(content)
                if content != part:
                    break
            value = _fold(parts).strip()
        mapping[key] = value
    return result


def parse_yaml_block(text: str) -> Any:
    if yaml is not None:
        return yaml.safe_load(text)
    return _parse_simple_yaml_mapping(text)


def strip_fenced_blocks(markdown: str) -> str:
    """Return markdown lines outside fenced code blocks."""
    kept: list[str] = []
    fence_marker: str | None = None
    fence_length = 0
    for line in markdown.splitlines():
        fence = re.match(r"^[ \t]*(?:(?:[-+*]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$", line)
        if fence:
            marker = fence.group(1)
            if fence_marker is None:
                fence_marker = marker[0]
                fence_length = len(marker)
            elif marker[0] == fence_marker and len(marker) >= fence_length and not fence.group(2).strip():
                fence_marker = None
                fence_length = 0
            continue
        if fence_marker is None:
            kept.append(line)
    return "\n".join(kept)


def validate_openai_yaml(skill_path: Path) -> list[str]:
    errors: list[str] = []
    openai_yaml = skill_path / "agents" / "openai.yaml"
    if not openai_yaml.is_file():
        return ["Missing agents/openai.yaml"]

    raw = openai_yaml.read_text(encoding="utf-8")
    try:
        data = parse_yaml_block(raw)
    except Exception as exc:
        return [f"Invalid YAML in agents/openai.yaml: {exc}"]
    interface = data.get("interface") if isinstance(data, dict) else None
    if not isinstance(interface, dict):
        return ["agents/openai.yaml must define an 'interface' mapping"]

    for key in REQUIRED_OPENAI_INTERFACE_KEYS:
        val = interface.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"agents/openai.yaml missing non-empty interface.{key}")
        elif "[TODO:" in val:
            errors.append(f"agents/openai.yaml interface.{key} contains TODO placeholder")

    return errors


def project_names(skills_root: Path) -> set[str]:
    """Package identifiers are also used in prose alongside sibling names."""
    manifests = {
        Path(__file__).resolve().parents[1] / "package.json",
        skills_root.parent / "package.json",
        *skills_root.glob("*/assets/*/package.json"),
    }
    names = set()
    for manifest in manifests:
        if not manifest.is_file():
            continue
        try:
            package = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # Optional metadata cannot exempt a name we couldn't read.
        if isinstance(package, dict) and isinstance(package.get("name"), str):
            names.add(package["name"])
    return names


def link_destinations(markdown: str) -> Iterator[tuple[re.Match[str], int, int]]:
    """Locate destination spans in inline links and reference definitions."""
    end = 0
    for opener in LINK_START.finditer(markdown):
        if opener.start() < end:
            continue
        start = end = opener.end()
        depth = 0
        while end < len(markdown) and markdown[end] != "\n":
            char = markdown[end]
            if MARKDOWN_ESCAPE.match(markdown, end):
                end += 2
                continue
            if opener["angle"]:
                if char == ">":
                    break
            elif char in " \t":
                # Keep accepting unencoded spaces in legacy inline filenames.
                if opener["definition"] or INLINE_TITLE.match(markdown, end + 1):
                    break
            elif char == "(":
                depth += 1
            elif char == ")":
                if not depth:
                    break
                depth -= 1
            end += 1
        if not opener["angle"]:
            while end > start and markdown[end - 1] in " \t":
                end -= 1
        if end > start:
            yield opener, start, end


def hide_external_labels(markdown: str, links: list[tuple[re.Match[str], int, int]]) -> str:
    """Blank the text of links that leave the pack. It can look like a local path."""
    labels: list[tuple[int, int]] = []
    names: set[str] = set()
    for opener, start, end in links:
        if not EXTERNAL_LINK.match(markdown, start, end):
            continue
        if opener["definition"]:
            names.add(" ".join(re.search(LINK_LABEL, opener[0])[1].split()).casefold())
            continue
        depth = 0
        for index in range(opener.start(), -1, -1):
            if markdown[index] in "[]" and markdown[index - 1:index] != "\\":
                depth += 1 if markdown[index] == "]" else -1
                if not depth:
                    labels.append((index, opener.start()))
                    break
    for reference in REFERENCE_LINK.finditer(markdown):
        if " ".join((reference[2] or reference[1]).split()).casefold() in names:
            labels.append(reference.span(1))
    characters = list(markdown)
    for start, end in labels:
        characters[start:end] = re.sub(r"[^\n]", " ", markdown[start:end])
    return "".join(characters)


def sibling_paths(markdown: str) -> Iterator[tuple[str | None, str, str]]:
    for path in referenced_paths(markdown):
        match = SIBLING_PREFIX.match(path)
        if match:
            yield match[1], match[2], path[match.end():]


def referenced_paths(markdown: str) -> Iterator[str]:
    """Parse each destination once, keeping URL decoding out of literal paths."""
    links = list(link_destinations(markdown))
    prose = hide_external_labels(markdown, links)
    cursor = 0
    for _, start, end in links:
        yield from literal_paths(prose[cursor:start])
        cursor = end
        destination = MARKDOWN_ESCAPE.sub(r"\1", markdown[start:end])
        yield unquote(re.split(r"[?#]", destination, maxsplit=1)[0])
    yield from literal_paths(prose[cursor:])


def literal_paths(markdown: str) -> Iterator[str]:
    for line in markdown.splitlines():
        matches = list(LITERAL_PREFIX.finditer(line))
        for match in matches:
            before = line[:match.start()]
            rest = line[match.end():]
            if before.endswith(("`", '"', "'")) and before[-1] in rest:
                resource = rest.partition(before[-1])[0]
                if not match[2]:
                    resource = resource.partition("#")[0]
                    if match[0].endswith("scripts/"):
                        resource = SCRIPT_ARGUMENTS.sub(r"\1", resource)
            else:
                if match[2] and not before.strip() and len(matches) == 1:
                    resource = rest.rstrip()
                else:
                    resource = re.split(r"""[\s`"'<>\[\]()|]""", rest, maxsplit=1)[0]
                resource = resource.partition("#")[0].rstrip(",;:")
                if resource.endswith(".") and not resource.endswith("/.."):
                    resource = resource[:-1]
            yield match[0] + resource


def validate_links(skill_path: Path, body: str, known_skills: set[str] | None) -> list[str]:
    errors: list[str] = []
    prose = strip_fenced_blocks(body)

    # 1. Local skill references mentioned outside code blocks (excluding sibling-prefixed paths)
    for path in referenced_paths(prose):
        rel = path.removeprefix("./")
        if not rel.startswith(("references/", "scripts/", "assets/")):
            continue
        target = skill_path / rel
        if not (target.is_dir() if rel.endswith("/") else target.is_file()):
            errors.append(f"Referenced local file does not exist: {rel}")

    # 2. Explicit <this-skill-dir>/<path> references anywhere in body (including code blocks)
    for match in re.finditer(r"<this-skill-dir>/([A-Za-z0-9._/-]+)", body):
        rel = match.group(1).rstrip("/.,);:")
        if not (skill_path / rel).exists():
            errors.append(f"Referenced <this-skill-dir>/{rel} does not exist")

    # 3. Cross-skill paths and sibling skill names when validating within a skill pack
    if known_skills is not None:
        skills_root = skill_path.parent
        for qualifier, sibling, resource in sibling_paths(body):
            if sibling not in known_skills:
                # Unqualified paths may belong to a project, e.g. my-game/scripts/player.gd.
                if qualifier:
                    errors.append(f"Referenced unknown sibling skill: {sibling}")
                continue
            target = skills_root / sibling / resource
            directory = resource.endswith("/") or resource in RESOURCE_DIRS
            if ".." in Path(resource).parts or not (target.is_dir() if directory else target.exists()):
                errors.append(f"Invalid or missing sibling resource: {sibling}/{resource}")

        # Existing prose uses bare names within a skill family. Use an explicit
        # $name for unprefixed skills or references to a new family.
        families = {name.split("-", 1)[0] for name in known_skills if "-" in name}
        projects = None
        for explicit, token in INLINE_SKILL_NAME.findall(prose):
            if token in known_skills:
                continue
            family, separator, _ = token.partition("-")
            if not explicit:
                if not separator or family not in families:
                    continue
                if projects is None:
                    projects = project_names(skills_root)
                if token in projects:
                    continue
            errors.append(f"Unknown sibling skill name in SKILL.md: {token}")

    return errors


def validate_skill(skill_path: Path, known_skills: set[str] | None = None) -> tuple[bool, list[str]]:
    skill_path = Path(skill_path)
    errors: list[str] = []

    skill_md = skill_path / "SKILL.md"
    if not skill_md.is_file():
        return False, ["SKILL.md not found"]

    content = skill_md.read_text(encoding="utf-8")
    if not content.startswith("---"):
        return False, ["No YAML frontmatter found"]

    match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return False, ["Invalid frontmatter format"]

    try:
        frontmatter = parse_yaml_block(match.group(1))
        if not isinstance(frontmatter, dict):
            return False, ["Frontmatter must be a YAML dictionary"]
    except Exception as exc:
        return False, [f"Invalid YAML in frontmatter: {exc}"]

    unexpected_keys = set(frontmatter.keys()) - ALLOWED_FRONTMATTER_KEYS
    if unexpected_keys:
        errors.append(
            f"Unexpected frontmatter key(s): {', '.join(sorted(unexpected_keys))}"
        )

    name = frontmatter.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("Missing or invalid 'name' in frontmatter")
    else:
        name = name.strip()
        if not re.match(r"^[a-z0-9-]+$", name):
            errors.append(f"Name '{name}' must be hyphen-case (a-z, 0-9, -)")
        if name.startswith("-") or name.endswith("-") or "--" in name:
            errors.append(f"Name '{name}' cannot start/end with '-' or contain '--'")
        if len(name) > MAX_SKILL_NAME_LENGTH:
            errors.append(f"Name exceeds {MAX_SKILL_NAME_LENGTH} characters ({len(name)})")
        if name != skill_path.name:
            errors.append(f"Frontmatter name '{name}' does not match directory '{skill_path.name}'")

    description = frontmatter.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append("Missing or invalid 'description' in frontmatter")
    else:
        description = description.strip()
        if description.startswith("[TODO:"):
            errors.append("Description contains an unfinished TODO placeholder")
        if "<" in description or ">" in description:
            errors.append("Description cannot contain angle brackets (< or >)")
        if len(description) > MAX_DESCRIPTION_LENGTH:
            errors.append(
                f"Description exceeds {MAX_DESCRIPTION_LENGTH} characters ({len(description)})"
            )
        summary = re.match(r".*?[.!?](?=\s|$)", description, re.DOTALL)
        if len(summary[0] if summary else description) > MAX_SUMMARY_LENGTH:
            errors.append(f"Description must open with a sentence of at most {MAX_SUMMARY_LENGTH} characters")

    body = content[match.end() :]
    prose = strip_fenced_blocks(body)
    for line in prose.splitlines():
        if re.fullmatch(r"[ ]{0,3}\[TODO:[^\n]*\][ \t]*", line):
            errors.append("Skill instructions contain an unfinished TODO placeholder")
            break

    errors.extend(validate_openai_yaml(skill_path))
    errors.extend(validate_links(skill_path, body, known_skills))

    return len(errors) == 0, errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python3 scripts/validate_skills.py <skills-dir-or-skill-dir>", file=sys.stderr)
        return 1

    target = Path(argv[1]).resolve()
    if not target.is_dir():
        print(f"Directory not found: {target}", file=sys.stderr)
        return 1

    if (target / "SKILL.md").is_file():
        skill_dirs = [target]
        known_skills = {p.parent.name for p in target.parent.glob("*/SKILL.md")
                        if p.is_file() and not p.parent.name.startswith(".")}
    else:
        # Every visible directory is a skill. A category directory would be
        # skipped by flat installers, so diagnose it even in a nonempty pack.
        skill_dirs = sorted(p for p in target.iterdir() if not p.name.startswith(".") and p.is_dir())
        if not skill_dirs:
            print(f"No skills found under: {target}", file=sys.stderr)
            return 1
        known_skills = {p.name for p in skill_dirs if (p / "SKILL.md").is_file()}

    failed = 0
    for skill_dir in skill_dirs:
        ok, errors = validate_skill(skill_dir, known_skills)
        if ok:
            print(f"OK   {skill_dir.name}")
        else:
            failed += 1
            print(f"FAIL {skill_dir.name}")
            for err in errors:
                print(f"  - {err}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
