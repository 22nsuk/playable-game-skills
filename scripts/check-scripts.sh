#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
bash -n install.sh
find scripts skills \( -name node_modules -o -name dist -o -name __pycache__ -o -name artifacts \
  -o -name coverage -o -name test-results -o -name playwright-report \) -prune -o \
  -type f \( -name '*.py' -o -name '*.sh' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.js' \) -print0 |
while IFS= read -r -d '' file; do
  case "$file" in
    *.sh) bash -n "$file" ;;
    *.py) "${PYTHON:-python3}" scripts/check-python-syntax.py "$file" ;;
    *) node --check "$file" ;;
  esac
done
