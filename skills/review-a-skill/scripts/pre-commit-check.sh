#!/bin/sh
# Validator Independence Rule: delegate to repository single-source-of-truth checker.
set -eu
repo_root=$(git rev-parse --show-toplevel)
checker="$repo_root/scripts/check_validator_independence.py"
if [ ! -f "$checker" ]; then
  echo "Validator Independence Rule: missing checker script $checker" >&2
  exit 1
fi
exec python3 "$checker" --staged --repo-root "$repo_root"
