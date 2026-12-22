#!/usr/bin/env python3
"""Create a new Night Ferry project for Godot 4 without changing an existing game."""

import argparse
from pathlib import Path
import shutil


TEMPLATE = Path(__file__).resolve().parents[1] / "assets/night-ferry"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new project directory (must not exist)")
    args = parser.parse_args()
    target = args.directory.expanduser().absolute()
    if TEMPLATE in target.resolve().parents:
        parser.error("choose a destination outside the bundled template")
    if not (TEMPLATE / "project.godot").is_file():
        parser.error(f"missing Godot template: {TEMPLATE}")
    try:
        shutil.copytree(TEMPLATE, target, ignore=shutil.ignore_patterns(".godot", "*.tmp", ".DS_Store"))
    except FileExistsError:
        parser.error(f"destination already exists: {target}")
    except OSError as error:
        parser.error(f"could not copy template: {error}")
    print(f"Created Godot 4 project at {target}")
    print(f'Run: godot --path "{target}"')


if __name__ == "__main__":
    main()
