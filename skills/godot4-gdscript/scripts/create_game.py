#!/usr/bin/env python3
"""Copy a standalone Godot 4 GDScript starter to a new directory."""

import argparse
from pathlib import Path
import shutil


ASSETS = Path(__file__).resolve().parents[1] / "assets"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", choices=("night-ferry", "realtime-2d", "realtime-3d"),
                        default="night-ferry", help="starter to copy (default: night-ferry)")
    parser.add_argument("directory", type=Path, help="new project directory (must not exist)")
    args = parser.parse_args()
    template = ASSETS / args.template
    target = args.directory.expanduser().absolute()
    if ASSETS in target.resolve().parents:
        parser.error("choose a destination outside the bundled templates")
    if not (template / "project.godot").is_file():
        parser.error(f"missing Godot template: {template}")
    try:
        shutil.copytree(template, target, ignore=shutil.ignore_patterns(".godot", "*.tmp", ".DS_Store"))
    except FileExistsError:
        parser.error(f"destination already exists: {target}")
    except OSError as error:
        parser.error(f"could not copy template: {error}")
    print(f"Created Godot 4 project at {target}")
    print(f'Run: godot --path "{target}"')


if __name__ == "__main__":
    main()
