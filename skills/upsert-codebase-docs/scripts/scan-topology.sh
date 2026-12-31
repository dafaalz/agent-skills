#!/usr/bin/env bash
# Symlink-safe shim delegating topology discovery to scan_topology.py.
set -euo pipefail
SCRIPT_DIR="$(python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).resolve().parent)' "$0")"
exec python3 "$SCRIPT_DIR/scan_topology.py" "$@"
