#!/usr/bin/env bash
# scan-topology.sh analyzes directory topology, manifests, and runtime constraints

set -euo pipefail

TARGET_DIR="${1:-.}"
if [ ! -d "$TARGET_DIR" ]; then
  printf 'Error: target directory not found: %s\n' "$TARGET_DIR" >&2
  exit 1
fi
cd -- "$TARGET_DIR"

python3 - <<'PY'
import json
import os
import re
from pathlib import Path

root = Path.cwd()
manifest_candidates = (
    "composer.json", "package.json", "Cargo.toml", "pyproject.toml", "go.mod", "pom.xml",
    "backend/composer.json", "backend/package.json", "backend/Cargo.toml",
    "backend/pyproject.toml", "backend/go.mod", "backend/pom.xml",
    "frontend/package.json", "client/package.json", "src-tauri/Cargo.toml",
)
manifests = [m for m in manifest_candidates if (root / m).is_file()]

def has_pkg_workspaces(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return isinstance(data, dict) and bool(data.get("workspaces"))
    except (OSError, json.JSONDecodeError):
        return False

def has_cargo_workspace(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        return bool(re.search(r"(?m)^\s*\[workspace\]\s*$", path.read_text(encoding="utf-8")))
    except OSError:
        return False

def extract_runtime_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    for rel in ("package.json", "frontend/package.json", "client/package.json", "backend/package.json"):
        p = root / rel
        if p.is_file():
            try:
                eng = json.loads(p.read_text(encoding="utf-8")).get("engines", {})
                if isinstance(eng, dict) and isinstance(eng.get("node"), str):
                    versions.setdefault("node", eng["node"])
            except (OSError, json.JSONDecodeError):
                pass
    for rel in ("composer.json", "backend/composer.json"):
        p = root / rel
        if p.is_file():
            try:
                req = json.loads(p.read_text(encoding="utf-8")).get("require", {})
                if isinstance(req, dict) and isinstance(req.get("php"), str):
                    versions.setdefault("php", req["php"])
            except (OSError, json.JSONDecodeError):
                pass
    for rel, key, pat in (
        ("pyproject.toml", "python", r'(?m)^\s*requires-python\s*=\s*["\']([^"\']+)["\']'),
        ("go.mod", "go", r"(?m)^go\s+([0-9]+\.[0-9]+(?:\.[0-9]+)?)"),
    ):
        p = root / rel
        if p.is_file():
            m = re.search(pat, p.read_text(encoding="utf-8", errors="replace"))
            if m:
                versions[key] = m.group(1)
    return versions

has_backend = (root / "backend").is_dir() and any(
    (root / f"backend/{f}").is_file() for f in ("composer.json", "package.json", "Cargo.toml", "pyproject.toml", "go.mod", "pom.xml")
)
fe_dir = "frontend" if (root / "frontend/package.json").is_file() else ("client" if (root / "client/package.json").is_file() else "")
is_monorepo = (
    any((root / f).is_file() for f in ("pnpm-workspace.yaml", "turbo.json", "nx.json", "lerna.json"))
    or has_pkg_workspaces(root / "package.json")
    or has_cargo_workspace(root / "Cargo.toml")
)
is_desktop = ((root / "src-tauri/Cargo.toml").is_file() and (root / "package.json").is_file()) or (
    any((root / d).is_dir() for d in ("ios", "android")) and (root / "package.json").is_file()
)

if has_backend and fe_dir:
    topology, targets = "multi-tier-decoupled", ["AGENTS.md", "backend/AGENTS.md", "backend/CODEBASE.md", f"{fe_dir}/AGENTS.md", f"{fe_dir}/CODEBASE.md"]
elif is_monorepo:
    topology, targets = "monorepo-workspace", ["AGENTS.md", "CODEBASE.md"]
elif is_desktop:
    topology, targets = "desktop-hybrid", ["AGENTS.md", "CODEBASE.md"]
else:
    topology, targets = "single-root", ["AGENTS.md", "CODEBASE.md"]

print(json.dumps({"directory": os.getcwd(), "topology": topology, "manifests": manifests, "runtime_versions": extract_runtime_versions(), "recommended_targets": targets}, indent=2))
PY
