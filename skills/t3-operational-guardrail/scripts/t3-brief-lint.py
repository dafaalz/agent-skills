#!/usr/bin/env python3
"""
T3 Pre-Flight Brief Linter (Fail-Closed, Out-of-Tree)
Location: ~/Library/Application Support/t3/bin/t3-brief-lint.py
De-collided Exit Codes:
  84: Agent-supplied or invalid session_id rejection
  85: Directory traversal or absolute path rejection
  86: Missing design anchor rejection
  87: Unauthorized tool allowlist request
  88: Symlink target or parent rejection
"""
import sys
import json
import os
import re
import tempfile
import uuid
from pathlib import Path

VALID_MODES = {"audit", "implement", "commit"}
VALID_TOOLS = {
    "view_file", "create_file", "edit_file", "run_command",
    "read_file", "write_file", "list_dir", "grep_search", "find_by_name",
    "search_web", "read_url_content", "delegate_task",
    "fs/read_text_file", "fs/write_text_file", "terminal/create",
}
_SECRET_TARGET_RE = re.compile(
    r"(^|/)(\.env(\.[^/]+)?|\.envrc|\.npmrc|\.pypirc|\.netrc|\.pgpass|\.htpasswd|"
    r"id_(?:rsa|ed25519|ecdsa|dsa)(?:_sk)?$|[^/]+\.(?:pem|key|p12|pfx|p8|jks))$",
    re.IGNORECASE,
)
_CONTROL_TARGET_RE = re.compile(
    r"(^|/)(\.git(/|$)|\.github(/|$)|package\.json$|composer\.json$|node_modules(/|$)|"
    r"task-manifest\.json$|trusted_root_hashes\.json$)",
    re.IGNORECASE,
)
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def has_symlink_component(p: Path) -> bool:
    if not p.parts:
        return False
    cur = Path(p.parts[0])
    if cur.is_symlink():
        return True
    for part in p.parts[1:]:
        cur = cur / part
        if cur.is_symlink():
            return True
    return False

EC_SYMLINK = 88
EC_AGENT_SUPPLIED_SESSION = 84
EC_LINT_TRAVERSAL = 85
EC_LINT_MISSING_ANCHOR = 86
EC_LINT_UNAUTHORIZED_TOOL = 87

def lint_brief(brief_path: str, session_id: str = None) -> int:
    path = Path(brief_path)
    if not path.exists():
        sys.stderr.write(f"[FATAL 85] Brief file not found: {brief_path}\n")
        return EC_LINT_TRAVERSAL

    try:
        with open(path, "r", encoding="utf-8") as f:
            brief = json.load(f)
    except Exception as e:
        sys.stderr.write(f"[FATAL 85] Malformed JSON in brief: {e}\n")
        return EC_LINT_TRAVERSAL
    if not isinstance(brief, dict):
        sys.stderr.write("[FATAL 85] Brief JSON root must be an object.\n")
        return EC_LINT_TRAVERSAL

    # 1. Deny Agent-Supplied Session ID (EC 84)
    if "session_id" in brief:
        sys.stderr.write("[LINT DENIED 84] Agent-supplied session_id prohibited. Session ID must be minted by orchestrator.\n")
        return EC_AGENT_SUPPLIED_SESSION

    # 2. Mode Validation
    mode = brief.get("mode")
    if mode not in VALID_MODES:
        sys.stderr.write(f"[LINT DENIED 85] Invalid mode: '{mode}'. Must be one of {VALID_MODES}\n")
        return EC_LINT_TRAVERSAL

    # 3. Target Paths Validation
    targets = brief.get("targets", [])
    if not targets or not isinstance(targets, list):
        sys.stderr.write("[LINT DENIED 85] Target paths must be a non-empty list.\n")
        return EC_LINT_TRAVERSAL

    for t in targets:
        if not isinstance(t, str) or not t.strip():
            sys.stderr.write(f"[LINT DENIED 85] Target path must be a non-empty string: {t!r}\n")
            return EC_LINT_TRAVERSAL
        p = Path(t)
        # Traversal check (EC 85)
        norm_t = t.strip()
        if "\\" in t or p.is_absolute() or ".." in p.parts or norm_t in {".", "./"}:
            sys.stderr.write(f"[LINT DENIED 85] Traversal, root, or absolute path prohibited: {t}\n")
            return EC_LINT_TRAVERSAL
        if _SECRET_TARGET_RE.search(norm_t) or _CONTROL_TARGET_RE.search(norm_t):
            sys.stderr.write(f"[LINT DENIED 85] Secret or control target path prohibited: {t}\n")
            return EC_LINT_TRAVERSAL
        # Symlink check across leaf and parent components (EC 88)
        if has_symlink_component(p):
            sys.stderr.write(f"[LINT DENIED 88] Symlink target rejected: {t}\n")
            return EC_SYMLINK
        if mode == "audit" and not p.exists():
            sys.stderr.write(f"[LINT DENIED 85] Target path does not exist for audit mode: {t}\n")
            return EC_LINT_TRAVERSAL

    # 4. Design Anchor Check (EC 86)
    anchor = brief.get("design_anchor")
    if anchor:
        if not isinstance(anchor, str):
            sys.stderr.write("[LINT DENIED 86] Design anchor must be a string.\n")
            return EC_LINT_MISSING_ANCHOR
        ap = Path(anchor)
        if "\\" in anchor or ap.is_absolute() or ".." in ap.parts or not ap.exists() or has_symlink_component(ap):
            sys.stderr.write(f"[LINT DENIED 86] Design anchor missing, unsafe, or symlink: {anchor}\n")
            return EC_LINT_MISSING_ANCHOR

    # 5. Tool Allowlist Check (EC 87)
    tools = brief.get("allowed_tools", [])
    if not tools or not isinstance(tools, list) or not all(isinstance(item, str) for item in tools):
        sys.stderr.write("[LINT DENIED 87] allowed_tools must be a non-empty list of strings.\n")
        return EC_LINT_UNAUTHORIZED_TOOL
    unknown_tools = set(tools) - VALID_TOOLS
    if unknown_tools:
        sys.stderr.write(f"[LINT DENIED 87] Unauthorized tools requested: {unknown_tools}\n")
        return EC_LINT_UNAUTHORIZED_TOOL

    # 6. Mint Session Manifest
    if session_id is not None:
        if ".." in session_id or not SESSION_ID_RE.fullmatch(session_id):
            sys.stderr.write(f"[LINT DENIED 84] Invalid session_id '{session_id}': traversal or unsafe characters prohibited.\n")
            return EC_AGENT_SUPPLIED_SESSION
    minted_session = session_id or str(uuid.uuid4())
    t3_root = Path(os.environ.get("T3_ROOT") or (Path.home() / "Library/Application Support/t3"))
    sessions_root = t3_root / "sessions"
    sess_dir = sessions_root / minted_session
    if not sess_dir.resolve().is_relative_to(sessions_root.resolve()):
        sys.stderr.write(f"[LINT DENIED 84] Session path escapes sessions root: {session_id}\n")
        return EC_AGENT_SUPPLIED_SESSION
    sess_dir.mkdir(parents=True, exist_ok=True)
    manifest_file = sess_dir / "task-manifest.json"

    manifest_data = {
        "session_id": minted_session,
        "mode": mode,
        "targets": targets,
        "allowed_tools": tools,
        "design_anchor": anchor,
        "test_policy": brief.get("test_policy", "contract"),
        "commit_allowed": False
    }

    fd, tmp_name = tempfile.mkstemp(prefix=".task-manifest.", suffix=".tmp", dir=sess_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as mf:
            json.dump(manifest_data, mf, indent=2)
            mf.flush()
            os.fsync(mf.fileno())
        os.replace(tmp_name, manifest_file)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise

    print(f"[LINT PASSED] Session '{minted_session}' manifest minted at {manifest_file}")
    return 0

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: t3-brief-lint.py <task_brief.json> [session_id]")
        sys.exit(1)
    sess_arg = sys.argv[2] if len(sys.argv) > 2 else None
    sys.exit(lint_brief(sys.argv[1], sess_arg))
