#!/usr/bin/env python3
"""Judge recorded success rates against targets set before the runs.

Exit 0 when every row passes, 1 when a row fails or is undecided, 2 for invalid input."""

import argparse
import json
import math
from pathlib import Path
import sys


Z = 1.959964  # two-sided 95%


class InvalidInput(ValueError):
    pass


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidInput(f"{label} must be a number")
    if not math.isfinite(value):
        raise InvalidInput(f"{label} must be finite")
    return value


def span(value, label, low=-math.inf, high=math.inf):
    if not isinstance(value, list) or len(value) != 2:
        raise InvalidInput(f"{label} must be [low, high]")
    first, last = (number(item, label) for item in value)
    if not low <= first <= last <= high:
        raise InvalidInput(f"{label} must be ordered and within its limits")
    return first, last


def counts(row, label):
    if not isinstance(row, dict):
        raise InvalidInput(f"{label} must be an object")
    values = []
    for key in ("successes", "trials"):
        value = row.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise InvalidInput(f"{label}: {key} must be a whole number of at least 0")
        values.append(value)
    successes, trials = values
    if not trials or successes > trials:
        raise InvalidInput(f"{label}: trials must be positive and cover the successes")
    return successes, trials


def wilson(successes, trials):
    rate = successes / trials
    scale = 1 + Z * Z / trials
    middle = (rate + Z * Z / (2 * trials)) / scale
    half = Z * math.sqrt(rate * (1 - rate) / trials + Z * Z / (4 * trials * trials)) / scale
    # Rounding can leave the end just short of 0 or 1 when every trial agrees.
    low = middle - half if successes else 0.0
    high = middle + half if successes < trials else 1.0
    return rate, low, high


def measure(row):
    """Return the value, its interval, the allowed range and the variance for one trial, in percent."""
    label = f"rate {row['id']}"
    successes, trials = counts(row, label)
    rate, low, high = wilson(successes, trials)
    variance = rate * (1 - rate)
    if ("target" in row) == ("change" in row):
        raise InvalidInput(f"{label}: use either target or change")
    if "target" in row:
        if "baseline" in row:
            raise InvalidInput(f"{label}: baseline belongs with change")
        limits = span(row["target"], f"{label}: target", 0, 100)
        return rate * 100, low * 100, high * 100, limits, variance, trials
    limits = span(row["change"], f"{label}: change", -100, 100)
    base_successes, base_trials = counts(row.get("baseline"), f"{label}: baseline")
    base, base_low, base_high = wilson(base_successes, base_trials)
    # Newcombe's interval for a difference between two independent rates.
    change = rate - base
    below = change - math.hypot(rate - low, base_high - base)
    above = change + math.hypot(high - rate, base - base_low)
    return (change * 100, below * 100, above * 100, limits, variance + base * (1 - base),
            min(trials, base_trials))


def judge(value, low, high, limits, variance, trials):
    first, last = limits
    if first < last and first <= low and high <= last:
        return "PASS", ""
    if high < first or low > last:
        return "FAIL", "Change the game or take the evidence to the user."
    if first == last:
        return "UNDECIDED", ("No sample can prove one exact value. Check an exact rule as a control beside "
                             "other rates, or alone in a separate deterministic test.")
    crossed = [value - first] if low < first else []
    if high > last:
        crossed.append(last - value)
    margin = round(min(crossed), 9)
    if margin > 0:
        needed = math.ceil(Z * Z * variance / (margin / 100) ** 2)
        if needed > trials:
            return "UNDECIDED", f"Move the value inward, or collect about {needed} trials per version."
        return "UNDECIDED", "Collect more trials."
    return "UNDECIDED", "Move the value toward the middle of the range."


def rows(data, key):
    items = data.get(key, [])
    if not isinstance(items, list):
        raise InvalidInput(f"{key} must be a list")
    seen = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"].strip():
            raise InvalidInput(f"Every entry in {key} needs an id")
        if item["id"] in seen:
            raise InvalidInput(f"Repeated id in {key}: {item['id']}")
        seen.add(item["id"])
    return items


def reject_constant(value):
    raise InvalidInput(f"{value} is not a finite number")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidInput(f"Duplicate key: {key}")
        result[key] = value
    return result


def integer(token):
    try:
        return int(token)
    except ValueError as error:
        raise InvalidInput("Integer too large to parse") from error


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"), parse_constant=reject_constant,
                          object_pairs_hook=unique_keys, parse_int=integer)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InvalidInput(f"Cannot read {path}: {error}") from error
    if not isinstance(data, dict) or isinstance(data.get("version"), bool) or data.get("version") != 1:
        raise InvalidInput(f"{path} must be an object with version 1")
    if not rows(data, "rates"):
        raise InvalidInput(f"{path} needs at least one rate")
    rows(data, "controls")
    return data


def tally(row):
    return f"{row['successes']}/{row['trials']}"


def require_same_expectations(data, previous):
    for key, fields in (("controls", ("expected",)), ("rates", ("target", "change"))):
        current = {row["id"]: row for row in rows(data, key)}
        for old in rows(previous, key):
            row = current.get(old["id"])
            if row is None:
                raise InvalidInput(f"Missing earlier entry in {key}: {old['id']}")
            for field in fields:
                if row.get(field) != old.get(field):
                    raise InvalidInput(f"Changed {field} for {old['id']}: {old.get(field)} became {row.get(field)}")
            baseline = old.get("baseline")
            if (key == "rates" and "change" in row and isinstance(baseline, dict)
                    and {"successes", "trials"} <= baseline.keys()
                    and any(baseline[field] != row["baseline"][field] for field in ("successes", "trials"))):
                print(f"NOTE rate {row['id']}: baseline changed from {tally(baseline)} to {tally(row['baseline'])}")


def display(value, limits):
    short = f"{value:.2f}"
    rounded = float(short)
    if rounded != value and any(min(value, rounded) <= edge <= max(value, rounded) for edge in limits):
        return str(value)
    return short


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", help="JSON file described in references/balance-tuning.md")
    parser.add_argument("--previous", help="Earlier results or plan. Check expectations and note changed baselines")
    args = parser.parse_args(argv)
    try:
        data = load(args.results)
        controls = []
        for row in rows(data, "controls"):
            low, high = span(row.get("expected"), f"control {row['id']}: expected")
            observed = number(row.get("observed"), f"control {row['id']}: observed")
            controls.append((row["id"], observed, low, high))
        measured = [(row, *measure(row)) for row in rows(data, "rates")]
        if args.previous:
            require_same_expectations(data, load(args.previous))
    except OverflowError:
        print("INVALID integer too large for interval calculations", file=sys.stderr)
        return 2
    except InvalidInput as error:
        print(f"INVALID {error}", file=sys.stderr)
        return 2

    sound = True
    for name, observed, low, high in controls:
        passed = low <= observed <= high
        sound &= passed
        print(f"{'PASS' if passed else 'FAIL'} control {name}: observed {observed}, expected {low} to {high}")
    if not controls:
        print("NOTE no controls declared, so the instrument is unverified")
    if not sound:
        print("Rates not judged. Fix the instrument and measure again.")

    accepted = sound
    if sound and len(measured) >= 10:
        print(f"NOTE judging {len(measured)} rates: each 95% interval is per row, not for the whole set")
    for row, value, low, high, limits, variance, trials in measured:
        verdict, advice = judge(value, low, high, limits, variance, trials) if sound else ("NOT JUDGED", "")
        accepted &= verdict == "PASS"
        samples = [row, row["baseline"]] if "change" in row else [row]
        unit = " points" if "change" in row else "%"
        summary = " vs baseline ".join(map(tally, samples))
        print(f"{verdict} rate {row['id']}: {display(value, limits)}{unit} "
              f"(95% {display(low, limits)} to {display(high, limits)}), "
              f"range {limits[0]} to {limits[1]}; {summary}. {advice}".rstrip())
        if any(min(s["successes"], s["trials"] - s["successes"]) < 5 for s in samples):
            print(f"NOTE rate {row['id']}: sparse counts (fewer than 5 successes or failures); "
                  "each 95% interval is per row")
    return 0 if accepted else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
