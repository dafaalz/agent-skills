#!/usr/bin/env python3
"""Inspect repository topology, manifests, safe .env drivers, and runtime dotfiles."""

from __future__ import annotations

import json
import os
import re
import stat
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

MAX_DOTFILE_BYTES = 256 * 1024

ENV_DRIVER_ALLOWLIST = (
    "DB_CONNECTION",
    "CACHE_DRIVER",
    "CACHE_STORE",
    "QUEUE_CONNECTION",
    "SESSION_DRIVER",
    "BROADCAST_DRIVER",
    "FILESYSTEM_DISK",
    "MAIL_MAILER",
)
ENUM_VALUE_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
MANIFEST_CANDIDATES = (
    "composer.json", "package.json", "Cargo.toml", "pyproject.toml", "go.mod", "pom.xml",
    "backend/composer.json", "backend/package.json", "backend/Cargo.toml",
    "backend/pyproject.toml", "backend/go.mod", "backend/pom.xml",
    "frontend/package.json", "client/package.json", "src-tauri/Cargo.toml",
)


def _has_pkg_workspaces(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return isinstance(data, dict) and bool(data.get("workspaces"))
    except (OSError, json.JSONDecodeError):
        return False


def _has_cargo_workspace(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        return bool(re.search(r"(?m)^\s*\[workspace\]\s*$", path.read_text(encoding="utf-8")))
    except OSError:
        return False


def _extract_runtime_versions(root: Path) -> dict[str, str]:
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


def _safe_read_text(path: Path, root: Path, max_bytes: int = MAX_DOTFILE_BYTES) -> str | None:
    """Read a regular non-symlink file inside root using a single fd bounded to max_bytes."""
    if path.is_symlink():
        return None
    root_resolved = root.resolve()
    try:
        resolved = path.resolve(strict=True)
    except OSError:
        return None
    if not resolved.is_relative_to(root_resolved):
        return None
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > max_bytes:
            return None
        chunks: list[bytes] = []
        remaining = max_bytes + 1
        while remaining > 0:
            chunk = os.read(fd, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        if len(data) > max_bytes:
            return None
        return data.decode("utf-8", errors="replace")
    except OSError:
        return None
    finally:
        os.close(fd)


def _extract_env_drivers(root: Path) -> tuple[dict[str, str], str | None]:
    env_file: Path | None = None
    env_source: str | None = None
    for candidate in (".env", ".env.example"):
        p = root / candidate
        if p.is_symlink():
            return {}, candidate
        if p.is_file():
            env_file = p
            env_source = candidate
            break
    if env_file is None:
        return {}, None

    raw_text = _safe_read_text(env_file, root)
    if raw_text is None:
        return {}, env_source
    allow = set(ENV_DRIVER_ALLOWLIST)
    drivers: dict[str, str] = {}
    raw_lines = raw_text.splitlines()

    for raw in raw_lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        if stripped.startswith("export "):
            stripped = stripped[7:].strip()
            if "=" not in stripped:
                continue
        key, val = stripped.split("=", 1)
        key = key.strip()
        if key not in allow:
            continue
        val = val.strip()
        if val and val[0] in ('"', "'"):
            quote = val[0]
            end_idx = val.find(quote, 1)
            if end_idx != -1:
                after = val[end_idx + 1 :].strip()
                if not after or after.startswith("#"):
                    val = val[1:end_idx].strip()
        elif " #" in val:
            val = val.split(" #", 1)[0].strip()
        elif val.startswith("#"):
            val = ""
        if not val:
            continue
        drivers[key] = val if ENUM_VALUE_RE.fullmatch(val) else "[REDACTED_NON_ENUM]"
    return drivers, env_source


def _sanitize_registry_url(raw_url: str) -> str | None:
    try:
        parts = urlsplit(raw_url.strip())
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host = parts.hostname
    if parts.port:
        host = f"{host}:{parts.port}"
    return urlunsplit((parts.scheme, host, parts.path, "", ""))


def _extract_runtime_dotfiles(root: Path) -> dict[str, object]:
    dotfiles: dict[str, object] = {}

    tv_text = _safe_read_text(root / ".tool-versions", root)
    if tv_text is not None:
        tools: dict[str, str] = {}
        for line in tv_text.splitlines():
            stripped = line.split("#", 1)[0].strip()
            if not stripped:
                continue
            parts = stripped.split()
            if len(parts) >= 2:
                tools[parts[0]] = " ".join(parts[1:])
        if tools:
            dotfiles[".tool-versions"] = tools

    for fname in (".nvmrc", ".node-version", ".python-version"):
        fp_text = _safe_read_text(root / fname, root)
        if fp_text is not None:
            val = next(
                (ln.strip() for ln in fp_text.splitlines() if ln.strip() and not ln.strip().startswith("#")),
                "",
            )
            if val:
                dotfiles[fname] = val

    mise_text = _safe_read_text(root / "mise.toml", root)
    if mise_text is not None:
        mise_tools: dict[str, str] = {}
        in_tools = False
        for raw in mise_text.splitlines():
            stripped = raw.split("#", 1)[0].strip()
            if not stripped:
                continue
            if stripped.startswith("[") and stripped.endswith("]"):
                in_tools = stripped.strip("[] ").lower() == "tools"
                continue
            if in_tools and "=" in stripped:
                k, v = stripped.split("=", 1)
                k = k.strip()
                v = v.strip().strip("\"'")
                if k and v and ENUM_VALUE_RE.fullmatch(v.replace(".", "").replace("+", "")):
                    mise_tools[k] = v
                elif k and v:
                    m = re.match(r"^[A-Za-z0-9_.+-]{1,32}$", v)
                    if m:
                        mise_tools[k] = m.group(0)
        if mise_tools:
            dotfiles["mise.toml"] = mise_tools

    npmrc_text = _safe_read_text(root / ".npmrc", root)
    if npmrc_text is not None:
        registries: list[str] = []
        for raw in npmrc_text.splitlines():
            stripped = raw.strip()
            if not stripped or stripped.startswith(("#", ";")) or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            key_clean = k.strip().lower()
            if key_clean == "registry" or key_clean.endswith(":registry"):
                safe_url = _sanitize_registry_url(v)
                if safe_url:
                    registries.append(f"{k.strip()}={safe_url}")
        if registries:
            dotfiles[".npmrc"] = registries

    return dotfiles


def scan_topology(target_dir: Path) -> dict[str, object]:
    root = target_dir.resolve()
    manifests = [m for m in MANIFEST_CANDIDATES if (root / m).is_file()]
    has_backend = (root / "backend").is_dir() and any(
        (root / f"backend/{f}").is_file()
        for f in ("composer.json", "package.json", "Cargo.toml", "pyproject.toml", "go.mod", "pom.xml")
    )
    fe_dir = (
        "frontend"
        if (root / "frontend/package.json").is_file()
        else ("client" if (root / "client/package.json").is_file() else "")
    )
    is_monorepo = (
        any((root / f).is_file() for f in ("pnpm-workspace.yaml", "turbo.json", "nx.json", "lerna.json"))
        or _has_pkg_workspaces(root / "package.json")
        or _has_cargo_workspace(root / "Cargo.toml")
    )
    is_desktop = ((root / "src-tauri/Cargo.toml").is_file() and (root / "package.json").is_file()) or (
        any((root / d).is_dir() for d in ("ios", "android")) and (root / "package.json").is_file()
    )

    if has_backend and fe_dir:
        topology = "multi-tier-decoupled"
        targets = ["AGENTS.md", "backend/AGENTS.md", "backend/CODEBASE.md", f"{fe_dir}/AGENTS.md", f"{fe_dir}/CODEBASE.md"]
    elif is_monorepo:
        topology = "monorepo-workspace"
        targets = ["AGENTS.md", "CODEBASE.md"]
    elif is_desktop:
        topology = "desktop-hybrid"
        targets = ["AGENTS.md", "CODEBASE.md"]
    else:
        topology = "single-root"
        targets = ["AGENTS.md", "CODEBASE.md"]

    env_drivers, env_source = _extract_env_drivers(root)
    return {
        "directory": str(root),
        "topology": topology,
        "manifests": manifests,
        "runtime_versions": _extract_runtime_versions(root),
        "runtime_dotfiles": _extract_runtime_dotfiles(root),
        "env_source": env_source,
        "env_drivers": env_drivers,
        "recommended_targets": targets,
    }


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    target = Path(args[0]) if args else Path(".")
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 1
    print(json.dumps(scan_topology(target), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
