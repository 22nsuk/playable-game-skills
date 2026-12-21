#!/usr/bin/env python3
"""Exercise the packaged routing CLI or grade a blind batch of agent decisions."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ROUTER = ROOT / "skills/game-router"
KINDS = ("should", "near-miss", "combo", "none")


def by_id(records):
    if not isinstance(records, list) or not records:
        raise ValueError("expected a non-empty JSON array")
    indexed = {}
    for record in records:
        key = record.get("id") if isinstance(record, dict) else None
        if not isinstance(key, str) or not key.strip() or key in indexed:
            raise ValueError(f"missing or duplicate id: {key!r}")
        indexed[key] = {k: v for k, v in record.items() if k != "id"}
    return indexed


def load_cases():
    cases = by_id(json.loads((ROOT / "evals/routing.json").read_text(encoding="utf-8")))
    if {case["kind"] for case in cases.values()} != set(KINDS):
        raise ValueError(f"expected all case groups: {KINDS}")
    available = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    for key, case in cases.items():
        if not isinstance(case["prompt"], str) or not case["prompt"].strip():
            raise ValueError(f"{key}: empty prompt")
        if not set(case["expected"]["skills"]) <= available:
            raise ValueError(f"{key}: expected skill is missing from the pack")
        if case["input"] is None:
            if case["expected"]["route"] != "resolve" or case["expected"]["skills"]:
                raise ValueError(f"{key}: an ambiguous project must resolve before skill selection")
        elif not isinstance(case["input"], dict):
            raise ValueError(f"{key}: expected CLI facts or null for an ambiguous project")
    return cases


def run_router(facts):
    command = [sys.executable, "-B", str(ROUTER / "scripts/route.py")]
    for name, value in facts.items():
        command.append("--" + name)
        command.extend(value if isinstance(value, list) else [value])
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise ValueError(f"routing failed for {facts}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def grade(cases, decisions):
    passed = dict.fromkeys(KINDS, 0)
    totals = dict.fromkeys(KINDS, 0)
    extra = decisions.keys() - cases.keys()
    if extra:
        print(f"Unexpected IDs: {sorted(extra)}")
    for key, case in cases.items():
        kind = case["kind"]
        totals[kind] += 1
        actual = decisions.get(key)
        if actual == case["expected"]:
            passed[kind] += 1
        else:
            print(f"FAIL {key} ({kind}) expected {case['expected']}, got {actual}")
    for kind in KINDS:
        print(f"{kind}: {passed[kind]}/{totals[kind]}")
    print(f"Matched {sum(passed.values())}/{len(cases)}")
    return int(bool(extra) or passed != totals)


def main():
    # Keep redirected bilingual batches portable across host code pages.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prompts", action="store_true", help="Export the skill and blind requests as JSON")
    mode.add_argument("--answers", help="Grade a JSON array of decisions from a file or - for stdin")
    args = parser.parse_args()
    try:
        cases = load_cases()
        if args.prompts:
            print(json.dumps({
                "task": "Apply the supplied skill to each independent request. Assume a complete pack. "
                        "Return only a JSON array with id, intent, route and skills for each first decision "
                        "before resolving missing facts. List downstream skill names in order or []. "
                        "Do not carry out the requests.",
                "skill": (ROUTER / "SKILL.md").read_text(encoding="utf-8"),
                "requests": [{"id": key, "prompt": case["prompt"]} for key, case in cases.items()],
            }, ensure_ascii=False, indent=2))
            return 0
        if args.answers is not None:
            print("Agent decisions")
            raw = sys.stdin.buffer.read() if args.answers == "-" else Path(args.answers).read_bytes()
            decisions = by_id(json.loads(raw))
        else:
            print("Packaged routing policy (preclassified inputs)")
            # The agent selects the project before the CLI can receive facts about it.
            agent_only = [key for key, case in cases.items() if case["input"] is None]
            if agent_only:
                print("Agent-only project selection (not run): " + ", ".join(agent_only))
                cases = {key: case for key, case in cases.items() if case["input"] is not None}
            if not cases:
                raise ValueError("no CLI cases to evaluate")
            decisions = {key: run_router(case["input"]) for key, case in cases.items()}
        return grade(cases, decisions)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
