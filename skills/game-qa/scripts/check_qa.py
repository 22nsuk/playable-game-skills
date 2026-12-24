#!/usr/bin/env python3
"""Check declared game QA coverage and local evidence. Never launch the game."""

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


RUNTIMES = ("web", "desktop", "simulator", "device", "headless")
KINDS = ("build", "logic", "play", "motion")
VISUAL = ("play", "motion")
WINDOWS_DEVICE = re.compile(r"con|prn|aux|nul|(?:com|lpt)[1-9]")


def unique_keys(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate JSON key {key!r}")
        data[key] = value
    return data


def decimal_number(token):
    # Binary floats can round distinct checkpoint values to the same number.
    try:
        value = Decimal(token)
    except InvalidOperation as error:
        raise ValueError(f"unsupported JSON number {token!r}") from error
    if not value.is_finite():
        raise ValueError(f"invalid JSON number {token!r}")
    return value


def read_object(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_float=decimal_number, parse_constant=decimal_number)
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object in {path}")
    return data


def same_json_value(left, right):
    # Python treats booleans as integers, including inside lists and dictionaries.
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            same_json_value(left[key], right[key]) for key in left
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            same_json_value(a, b) for a, b in zip(left, right)
        )
    return left == right


def text(data, field):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"missing or empty {field}")
    return value


def identifier(data, field):
    value = text(data, field)
    if not re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", value):
        raise ValueError(f"invalid {field} {value!r}")
    # Both identifiers become directory names, including for plans created on Unix.
    if WINDOWS_DEVICE.fullmatch(value):
        raise ValueError(f"invalid {field} {value!r}: reserved Windows device name")
    return value


def validate_plan(plan):
    if type(plan.get("version")) is not int or plan["version"] != 1:
        raise ValueError("expected QA plan version 1")
    identifier(plan, "runId")
    text(plan, "revision")
    checks = plan.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("checks must be a nonempty array")
    seen = set()
    for check in checks:
        if not isinstance(check, dict):
            raise ValueError("expected a check object")
        key = identifier(check, "id")
        if key in seen:
            raise ValueError(f"duplicate check id {key}")
        seen.add(key)
        for field, choices in (("runtime", RUNTIMES), ("kind", KINDS),
                               ("build", ("development", "release"))):
            if text(check, field) not in choices:
                raise ValueError(f"{key}: {field} must be one of {choices}")
        text(check, "target")
        text(check, "expected")
        if check["kind"] in VISUAL and check["runtime"] == "headless":
            raise ValueError(f"{key}: headless cannot establish {check['kind']}")
        if check["runtime"] == "web" and check["kind"] in VISUAL:
            url = text(check, "url")
            parsed = urlsplit(url)
            # urlsplit defers validation of the port until it is read.
            _ = parsed.port
            if (parsed.scheme not in ("http", "https") or not parsed.hostname
                    or any(c.isspace() or ord(c) < 32 for c in url)):
                raise ValueError(f"{key}: expected an HTTP(S) url")
        elif "url" in check:
            raise ValueError(f"{key}: url applies only to web play or motion")


def replay_check(check):
    # A fresh local preview may bind a different port. Keep the exact URL for
    # result verification and preserve the host, path, query and fragment here.
    if "url" not in check:
        return check
    url = re.sub(r"^(https?://(?:localhost|127\.0\.0\.1|\[::1\])):[0-9]+(?=[/?#]|$)",
                 r"\1:<port>", check["url"], flags=re.IGNORECASE)
    return dict(check, url=url)


def validate_replay(baseline, plan):
    if plan["runId"] == baseline["runId"]:
        raise ValueError("replay requires a new runId")
    current = {check["id"]: check for check in plan["checks"]}
    for check in baseline["checks"]:
        key = check["id"]
        if key not in current:
            raise ValueError(f"missing baseline check: {key}")
        if not same_json_value(replay_check(current[key]), replay_check(check)):
            raise ValueError(f"changed baseline check: {key}")


def local_file(folder, name):
    if any(c in name for c in "/\\:") or name in (".", ".."):
        raise ValueError(f"expected a local filename, got {name!r}")
    path = folder / name
    if path.resolve() != path or not path.is_file() or not path.stat().st_size:
        raise ValueError(f"missing, empty or linked file {path}")
    return path


STILL_BRANDS = {b"avif", b"avis", b"mif1", b"msf1", b"heic", b"heix", b"hevc", b"hevx",
                b"heim", b"heis", b"hevm", b"hevs", b"j2ki", b"j2is", b"jxl "}


def check_capture(path, kind):
    with path.open("rb") as stream:
        header = stream.read(16)
        if path.suffix.lower() == ".mp4" and header[4:8] == b"ftyp":
            size = int.from_bytes(header[:4], "big")
            brand_version = header[8:16]
            if size == 1:
                size = int.from_bytes(brand_version, "big")
                brand_version = stream.read(8)
            elif size == 0:
                size = path.stat().st_size
            if len(brand_version) != 8 or not stream.tell() <= size <= path.stat().st_size or size % 4:
                raise ValueError(f"unexpected motion capture ftyp size in {path}")
            if brand_version[:4] in STILL_BRANDS or any(
                stream.read(4) in STILL_BRANDS for _ in range(stream.tell(), size, 4)
            ):
                raise ValueError(f"still image brand in motion capture {path}")
    suffix = path.suffix.lower()
    if kind == "play":
        valid = (suffix == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n")
                 or suffix in (".jpg", ".jpeg") and header.startswith(b"\xff\xd8\xff"))
    else:
        valid = (suffix == ".webm" and header.startswith(b"\x1aE\xdf\xa3")
                 or suffix == ".mp4" and header[4:8] == b"ftyp")
    if len(header) < 16 or not valid:
        raise ValueError(f"unexpected {kind} capture header in {path}")


def inspect_result(folder, plan, check):
    report = local_file(folder, "result.json")
    result = read_object(report)
    for field in ("runId", "revision"):
        if result.get(field) != plan[field]:
            raise ValueError(f"{field} differs from plan")
    if not same_json_value(result.get("check"), check):
        raise ValueError("check differs from plan")
    status = text(result, "status")
    observed = text(result, "observed")
    if status in ("fail", "not-run"):
        return status, observed
    if status != "pass":
        raise ValueError(f"invalid status {status!r}")
    text(result, "command")
    log = local_file(folder, text(result, "log"))
    if log.samefile(report) or log.suffix.lower() not in (".log", ".txt", ".json", ".xml"):
        raise ValueError("supply a separate test or runtime log")
    kind = check["kind"]
    if kind in VISUAL:
        if "url" in check and result.get("verifiedUrl") != check["url"]:
            raise ValueError("verifiedUrl differs from plan")
        if kind == "play":
            text(result, "input")
        capture = local_file(folder, text(result, "capture"))
        if capture.samefile(log):
            raise ValueError("capture must be separate from log")
        check_capture(capture, kind)
    return status, observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="version 1 QA plan JSON")
    parser.add_argument("--baseline-plan", type=Path,
                        help="require coverage from this previous plan without reading its results")
    parser.add_argument("--plan-only", action="store_true", help="validate before collecting evidence")
    args = parser.parse_args()
    try:
        path = args.plan.resolve()
        plan = read_object(path)
        validate_plan(plan)
        if args.baseline_plan:
            baseline = read_object(args.baseline_plan)
            validate_plan(baseline)
            validate_replay(baseline, plan)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    checks = plan["checks"]
    if args.plan_only:
        print(f"Valid plan for {len(checks)} checks. Results were not inspected.")
        return 0
    passed = 0
    for check in checks:
        key = check["id"]
        try:
            status, detail = inspect_result(path.parent / plan["runId"] / key, plan, check)
        except (OSError, ValueError, RuntimeError) as error:
            status, detail = "invalid", str(error)
        print(f"{status.upper()} {key} ({check['runtime']}, {check['build']}): {detail}")
        passed += status == "pass"
    print(f"{passed}/{len(checks)} declared passes with supporting files. Review observations and media manually.")
    return int(passed != len(checks))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
