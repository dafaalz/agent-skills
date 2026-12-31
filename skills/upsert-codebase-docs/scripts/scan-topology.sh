#!/usr/bin/env bash
# scan-topology.sh analyzes directory topology and detects documentation targets

set -euo pipefail

TARGET_DIR="${1:-.}"
cd "$TARGET_DIR"

TOPOLOGY="single-root"
TARGETS=()
MANIFESTS=()

# Check for multi-tier decoupled architecture
if [[ -d "backend" && -d "frontend" ]]; then
    if [[ -f "backend/composer.json" || -f "backend/package.json" || -f "backend/Cargo.toml" ]] && \
       [[ -f "frontend/package.json" ]]; then
        TOPOLOGY="multi-tier-decoupled"
        TARGETS+=("AGENTS.md (Root Orchestrator)")
        TARGETS+=("backend/AGENTS.md" "backend/CODEBASE.md")
        TARGETS+=("frontend/AGENTS.md" "frontend/CODEBASE.md")
    fi
fi

# Check for desktop hybrid (Tauri)
if [[ "$TOPOLOGY" == "single-root" && -d "src-tauri" ]]; then
    if [[ -f "src-tauri/Cargo.toml" && -f "package.json" ]]; then
        TOPOLOGY="desktop-hybrid"
        TARGETS+=("AGENTS.md" "CODEBASE.md")
    fi
fi

# Check for monorepo workspace
if [[ "$TOPOLOGY" == "single-root" ]]; then
    if [[ -f "pnpm-workspace.yaml" || -f "turbo.json" || -f "nx.json" || -f "lerna.json" ]]; then
        TOPOLOGY="monorepo-workspace"
        TARGETS+=("AGENTS.md (Root Monorepo Router)" "CODEBASE.md (Workspace Topology)")
    fi
fi

# Fallback to single-root application
if [[ "$TOPOLOGY" == "single-root" ]]; then
    TARGETS+=("AGENTS.md" "CODEBASE.md")
fi

# Detect manifests present
[[ -f "composer.json" ]] && MANIFESTS+=("composer.json")
[[ -f "package.json" ]] && MANIFESTS+=("package.json")
[[ -f "Cargo.toml" ]] && MANIFESTS+=("Cargo.toml")
[[ -f "pyproject.toml" ]] && MANIFESTS+=("pyproject.toml")
[[ -f "go.mod" ]] && MANIFESTS+=("go.mod")
[[ -f "backend/composer.json" ]] && MANIFESTS+=("backend/composer.json")
[[ -f "backend/package.json" ]] && MANIFESTS+=("backend/package.json")
[[ -f "backend/Cargo.toml" ]] && MANIFESTS+=("backend/Cargo.toml")
[[ -f "frontend/package.json" ]] && MANIFESTS+=("frontend/package.json")
[[ -f "src-tauri/Cargo.toml" ]] && MANIFESTS+=("src-tauri/Cargo.toml")

python3 - "$TOPOLOGY" "${#MANIFESTS[@]}" "${MANIFESTS[@]}" "${TARGETS[@]}" <<'PY'
import json, os, sys
topology = sys.argv[1]
m_count = int(sys.argv[2])
manifests = sys.argv[3 : 3 + m_count]
targets = sys.argv[3 + m_count :]
print(json.dumps({
    "directory": os.getcwd(),
    "topology": topology,
    "manifests": manifests,
    "recommended_targets": targets,
}, indent=2))
PY
