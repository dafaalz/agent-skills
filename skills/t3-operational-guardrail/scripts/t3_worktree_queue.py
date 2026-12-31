#!/usr/bin/env python3
"""
T3 Subagent Semantic-Unit Worktree Isolation & Merge Queue (Stdlib-Only)
Location: ~/Library/Application Support/t3/bin/t3_worktree_queue.py
Features:
- Enforces semantic-unit locking (e.g. controller + Blade pair)
- Prevents cross-subagent collisions on interdependent files
- Exit Code 81: Worktree Queue Conflict (Human Approval Required)
"""
import fcntl
import json
import os
import sys
import tempfile
from pathlib import Path

QUEUE_DIR = Path.home() / "Library/Application Support/t3/worktrees"
QUEUE_DIR.mkdir(parents=True, exist_ok=True)
LOCK_FILE = QUEUE_DIR / "locked_units.json"
LOCK_MUTEX = QUEUE_DIR / "locked_units.lock"
EC_WORKTREE_CONFLICT = 81


def _normalize_paths(paths: list[str]) -> list[str]:
    normed = []
    for raw in paths:
        cleaned = raw.strip()
        if cleaned:
            normed.append(str(Path(cleaned).resolve()))
    return sorted(set(normed))


def _paths_overlap(paths_a: list[str], paths_b: list[str]) -> list[str]:
    conflicts = []
    for a in paths_a:
        for b in paths_b:
            if a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep):
                conflicts.append(a if len(a) >= len(b) else b)
    return sorted(set(conflicts))


def load_locks() -> dict:
    if not LOCK_FILE.exists():
        return {}
    try:
        with open(LOCK_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("lock state root is not a JSON object")
        return data
    except Exception as exc:
        sys.stderr.write(f"[QUEUE CONFLICT 81] Corrupt lock state ({LOCK_FILE}): {exc}\n")
        sys.exit(EC_WORKTREE_CONFLICT)


def save_locks(locks: dict) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".locked_units.", suffix=".tmp", dir=QUEUE_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(locks, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, LOCK_FILE)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def register_semantic_unit(session_id: str, unit_name: str, paths: list[str]) -> None:
    norm_paths = _normalize_paths(paths)
    with open(LOCK_MUTEX, "a+", encoding="utf-8") as mutex:
        fcntl.flock(mutex.fileno(), fcntl.LOCK_EX)
        try:
            locks = load_locks()
            existing = locks.get(unit_name)
            if isinstance(existing, dict) and existing.get("owner") != session_id:
                sys.stderr.write(f"[QUEUE CONFLICT 81] Semantic unit '{unit_name}' is already owned by {existing.get('owner')}.\n")
                sys.exit(EC_WORKTREE_CONFLICT)
            for _, data in locks.items():
                if not isinstance(data, dict) or data.get("owner") == session_id:
                    continue
                overlap = _paths_overlap(norm_paths, _normalize_paths(data.get("paths", [])))
                if overlap:
                    sys.stderr.write(f"[QUEUE CONFLICT 81] Semantic unit '{unit_name}' conflicts on paths {overlap} with owner {data.get('owner')}.\n")
                    sys.stderr.write("Human approval or serialized queuing required.\n")
                    sys.exit(EC_WORKTREE_CONFLICT)
            locks[unit_name] = {"owner": session_id, "paths": norm_paths}
            save_locks(locks)
        finally:
            fcntl.flock(mutex.fileno(), fcntl.LOCK_UN)
    print(f"[WORKTREE LOCKED] Session '{session_id}' acquired semantic unit '{unit_name}' ({len(norm_paths)} paths).")


def release_units(session_id: str) -> None:
    with open(LOCK_MUTEX, "a+", encoding="utf-8") as mutex:
        fcntl.flock(mutex.fileno(), fcntl.LOCK_EX)
        try:
            locks = load_locks()
            remaining = {k: v for k, v in locks.items() if not isinstance(v, dict) or v.get("owner") != session_id}
            save_locks(remaining)
        finally:
            fcntl.flock(mutex.fileno(), fcntl.LOCK_UN)
    print(f"[WORKTREE RELEASED] Session '{session_id}' released all semantic unit locks.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: t3_worktree_queue.py <register|release> <session_id> [unit_name] [paths_comma_separated]")
        sys.exit(1)

    action = sys.argv[1]
    sess = sys.argv[2]

    if action == "register":
        uname = sys.argv[3] if len(sys.argv) > 3 else "default_unit"
        upaths = sys.argv[4].split(",") if len(sys.argv) > 4 else []
        register_semantic_unit(sess, uname, upaths)
    elif action == "release":
        release_units(sess)
    else:
        sys.exit(1)
