#!/usr/bin/env python3
"""
T3 ACP Call Path Gateway (Fail-Closed, Out-of-Tree)
Location: ~/Library/Application Support/t3/bin/t3_acp_gateway.py
Handles:
- MCP tools/call
- ACP fs/read_text_file and fs/write_text_file
- ACP terminal/create
- Native tool/execute
Tracks hash-chained ledgers with out-of-band pinned_last_hash.
Verifies runtime attestation of control binaries against trusted root.
"""
import fcntl
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

T3_ROOT = Path(os.environ.get("T3_ROOT") or (Path.home() / "Library/Application Support/t3"))
DISPATCH_BIN = T3_ROOT / "bin/t3_dispatch.py"
LEDGER_DIR = T3_ROOT / "ledgers"

FALLBACK_TURN_CAP = 8
_ACP_CANONICAL_TOOL = {
    "fs/write_text_file": "edit_file",
    "fs/read_text_file": "view_file",
    "terminal/create": "run_command",
}

def verify_runtime_attestation():
    trusted_file = LEDGER_DIR / "trusted_root_hashes.json"
    if not trusted_file.exists():
        sys.stderr.write("[GATEWAY DENIED 80] Missing trusted root attestation ledger: FAIL-CLOSED.\n")
        return False
    try:
        with open(trusted_file, "r") as f:
            trusted_data = json.load(f)
        hashes = trusted_data.get("bin_hashes", {})
        if not hashes:
            sys.stderr.write("[GATEWAY DENIED 80] Empty trusted root attestation ledger: FAIL-CLOSED.\n")
            return False
        for fname, exp_hash in hashes.items():
            fpath = T3_ROOT / "bin" / fname
            if not fpath.exists():
                sys.stderr.write(f"[GATEWAY DENIED 80] Control binary missing: {fname}\n")
                return False
            cur_hash = hashlib.sha256(fpath.read_bytes()).hexdigest()
            if cur_hash != exp_hash:
                sys.stderr.write(f"[GATEWAY DENIED 80] Control binary runtime integrity violation: {fname}\n")
                return False
    except Exception as e:
        sys.stderr.write(f"[GATEWAY DENIED 80] Attestation check failure: {e}\n")
        return False
    return True

_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def _safe_session_path(prefix: str, session_id: str, suffix: str) -> Path:
    if not isinstance(session_id, str) or not _SESSION_ID_RE.fullmatch(session_id) or ".." in session_id:
        raise ValueError(f"Invalid session_id: {session_id!r}")
    base = LEDGER_DIR.resolve()
    candidate = (base / f"{prefix}{session_id}{suffix}").resolve()
    if not candidate.is_relative_to(base):
        raise ValueError(f"Session path escapes ledger root: {candidate}")
    return candidate


def verify_and_get_tail_hash(ledger_file: Path, pinned_file: Path | None = None) -> str:
    prev = "0" * 64
    prev_before_tail = prev
    if ledger_file.exists() and ledger_file.stat().st_size > 0:
        with open(ledger_file, "r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise RuntimeError(f"Corrupt ledger JSON at {ledger_file}:{lineno}: {exc}") from exc
                if not isinstance(obj, dict) or obj.get("prev_hash") != prev:
                    raise RuntimeError(f"Ledger hash chain broken at {ledger_file}:{lineno}")
                prev_before_tail = prev
                prev = hashlib.sha256(line.encode("utf-8")).hexdigest()

    if pinned_file is not None:
        if pinned_file.exists():
            pinned_hash = pinned_file.read_text(encoding="utf-8").strip()
            if not _HEX64_RE.fullmatch(pinned_hash):
                raise RuntimeError(f"Corrupt pinned hash file: {pinned_file}")
            if pinned_hash != prev:
                if pinned_hash == prev_before_tail and prev_before_tail != ("0" * 64):
                    return prev
                raise RuntimeError(f"Ledger hash mismatch: pinned={pinned_hash} tail={prev}")
            return pinned_hash
        if prev != ("0" * 64):
            raise RuntimeError(f"Missing pinned hash for non-empty ledger: {ledger_file}")
    return prev


get_last_line_hash = verify_and_get_tail_hash


def append_ledger(session_id: str, entry: dict) -> None:
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)
    ledger_file = _safe_session_path("enforcement-", session_id, ".jsonl")
    pinned_file = _safe_session_path("pinned-", session_id, ".sha256")
    lock_file = _safe_session_path("enforcement-", session_id, ".lock")
    with open(lock_file, "a+", encoding="utf-8") as mutex:
        fcntl.flock(mutex.fileno(), fcntl.LOCK_EX)
        try:
            entry["ts"] = time.time()
            entry["prev_hash"] = get_last_line_hash(ledger_file, pinned_file)
            line = json.dumps(entry, sort_keys=True)
            curr_hash = hashlib.sha256(line.encode("utf-8")).hexdigest()
            with open(ledger_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
                f.flush()
                os.fsync(f.fileno())
            fd, tmp_name = tempfile.mkstemp(prefix=".pinned.", suffix=".tmp", dir=LEDGER_DIR)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as pf:
                    pf.write(curr_hash + "\n")
                    pf.flush()
                    os.fsync(pf.fileno())
                os.replace(tmp_name, pinned_file)
            except Exception:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
        finally:
            fcntl.flock(mutex.fileno(), fcntl.LOCK_UN)


def inject_pinned(manifest_path: Path, ctx: list) -> str:
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest missing: {manifest_path}")
    data = manifest_path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    pinned_block = f"[PINNED sha256={digest}]\n{data.decode('utf-8')}\n[/PINNED]"
    ctx.insert(0, pinned_block)
    return digest


def handle_tool_call(session_id: str, tool_name: str, args: dict, manifest_path: Path = None, expected_hash: str = None, turn_count: int = 1, is_fallback: bool = False) -> dict:
    if not verify_runtime_attestation():
        return {"status": "denied", "exit_code": 80, "error": "Control binary runtime attestation mismatch"}
    if not isinstance(session_id, str) or not _SESSION_ID_RE.fullmatch(session_id) or ".." in session_id:
        return {"status": "denied", "exit_code": 80, "error": "Invalid session_id"}
    if is_fallback and turn_count > FALLBACK_TURN_CAP:
        sys.stderr.write(f"[GATEWAY DENIED 78] Fallback mode turn cap exceeded ({turn_count} > {FALLBACK_TURN_CAP}).\n")
        return {"status": "denied", "exit_code": 78, "error": "Fallback turn cap exceeded"}

    if tool_name in {"run_command", "terminal/create"}:
        cmd = str(args.get("command", ""))
        extra_args = args.get("args", [])
        if extra_args is None:
            extra_args = []
        if not isinstance(extra_args, list):
            return {"status": "denied", "exit_code": 80, "error": "args must be a list"}
        payload = f"{cmd} {' '.join(shlex.quote(str(a)) for a in extra_args)}" if extra_args else cmd
    elif tool_name in {"edit_file", "create_file", "view_file", "fs/read_text_file", "fs/write_text_file"}:
        payload = str(args.get("path", ""))
    elif tool_name in {"read_url_content", "search_web"}:
        payload = str(args.get("url", "") or args.get("query", ""))
    else:
        payload = ""

    targets_str = ""
    if manifest_path is not None:
        try:
            with open(manifest_path, "r", encoding="utf-8") as mf:
                mdata = json.load(mf)
            if not isinstance(mdata, dict):
                raise ValueError("manifest root must be a JSON object")
            targets = mdata.get("targets", [])
            if not isinstance(targets, list) or not all(isinstance(t, str) for t in targets):
                raise ValueError("manifest targets must be a list of strings")
            targets_str = ",".join(targets)
            canon_tool = _ACP_CANONICAL_TOOL.get(tool_name, tool_name)
            if mdata.get("mode") == "audit" and tool_name in {"edit_file", "create_file", "fs/write_text_file"}:
                return {"status": "denied", "exit_code": 80, "error": f"Mutation tool '{tool_name}' prohibited in audit mode"}
            allowed_tools = mdata.get("allowed_tools")
            if allowed_tools is not None:
                if not isinstance(allowed_tools, list) or not all(isinstance(t, str) for t in allowed_tools):
                    raise ValueError("manifest allowed_tools must be a list of strings")
                if tool_name not in allowed_tools and canon_tool not in allowed_tools:
                    return {"status": "denied", "exit_code": 87, "error": f"Tool '{tool_name}' not in manifest allowed_tools"}
        except Exception as exc:
            sys.stderr.write(f"[GATEWAY DENIED 80] Manifest parse failure ({manifest_path}): {exc}\n")
            return {"status": "denied", "exit_code": 80, "error": f"Manifest parse failure: {exc}"}

    cmd = [sys.executable, str(DISPATCH_BIN), "--tool", tool_name, "--payload", payload, "--targets", targets_str, "--session", session_id]
    if expected_hash:
        cmd.extend(["--hash", expected_hash])

    # Enforce scrubbed environment without external GIT config injection
    sub_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    sub_env["GIT_CONFIG_NOSYSTEM"] = "1"
    sub_env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    sub_env["GIT_ATTR_NOSYSTEM"] = "1"
    sub_env["GIT_EDITOR"] = "true"
    sub_env["GIT_PAGER"] = "cat"

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, env=sub_env, timeout=60)
    except subprocess.TimeoutExpired:
        return {"status": "denied", "exit_code": 80, "error": "Dispatcher invocation timed out"}

    log_entry = {
        "session_id": session_id,
        "tool": tool_name,
        "payload": payload,
        "returncode": res.returncode,
        "stdout": res.stdout.strip()[:2048],
        "stderr": res.stderr.strip()[:2048],
    }
    try:
        append_ledger(session_id, log_entry)
    except Exception as exc:
        sys.stderr.write(f"[GATEWAY DENIED 80] Ledger integrity failure: {exc}\n")
        return {"status": "denied", "exit_code": 80, "error": f"Ledger integrity failure: {exc}"}

    if res.returncode != 0:
        return {
            "status": "denied",
            "exit_code": res.returncode,
            "error": res.stderr.strip()
        }

    return {
        "status": "allowed",
        "exit_code": 0,
        "stdout": res.stdout.strip()
    }

def run_jsonrpc_loop():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        if not isinstance(req, dict):
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})
        if not isinstance(params, dict):
            if req_id is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Invalid params"}}) + "\n")
                sys.stdout.flush()
            continue

        # Handle MCP tools/call
        if method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            session_id = params.get("session_id", "default")
            manifest_p = T3_ROOT / f"sessions/{session_id}/task-manifest.json"
            res = handle_tool_call(session_id, tool_name, tool_args, manifest_path=manifest_p)

        # Handle ACP fs/write_text_file
        elif method == "fs/write_text_file":
            session_id = params.get("sessionId", "default")
            manifest_p = T3_ROOT / f"sessions/{session_id}/task-manifest.json"
            res = handle_tool_call(session_id, "fs/write_text_file", params, manifest_path=manifest_p)

        # Handle ACP fs/read_text_file
        elif method == "fs/read_text_file":
            session_id = params.get("sessionId", "default")
            manifest_p = T3_ROOT / f"sessions/{session_id}/task-manifest.json"
            res = handle_tool_call(session_id, "fs/read_text_file", params, manifest_path=manifest_p)

        # Handle ACP terminal/create
        elif method == "terminal/create":
            session_id = params.get("sessionId", "default")
            manifest_p = T3_ROOT / f"sessions/{session_id}/task-manifest.json"
            res = handle_tool_call(session_id, "terminal/create", params, manifest_path=manifest_p)

        # Handle native tool/execute
        elif method == "tool/execute":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})
            session_id = params.get("session_id", "default")
            manifest_p = T3_ROOT / f"sessions/{session_id}/task-manifest.json"
            res = handle_tool_call(session_id, tool_name, tool_args, manifest_path=manifest_p)

        else:
            if req_id is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}) + "\n")
                sys.stdout.flush()
            continue

        if res["status"] == "denied":
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": res["exit_code"],
                    "message": res["error"]
                }
            }
        else:
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": res["stdout"]
                }
            }
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--jsonrpc":
        run_jsonrpc_loop()
    elif len(sys.argv) >= 4:
        sess = sys.argv[1]
        tname = sys.argv[2]
        try:
            targs = json.loads(sys.argv[3])
        except json.JSONDecodeError as exc:
            sys.stderr.write(f"[GATEWAY DENIED 80] Invalid tool args JSON: {exc}\n")
            sys.exit(80)
        if not isinstance(targs, dict):
            sys.stderr.write("[GATEWAY DENIED 80] Tool args JSON must be an object.\n")
            sys.exit(80)
        mpath = Path(sys.argv[4]) if len(sys.argv) > 4 else None
        ehash = sys.argv[5] if len(sys.argv) > 5 else None
        out = handle_tool_call(sess, tname, targs, mpath, ehash)
        print(json.dumps(out, indent=2))
        sys.exit(out["exit_code"])
    else:
        sys.exit(1)
