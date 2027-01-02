#!/usr/bin/env python3
"""
T3 Model Router & Circuit Breaker (Stdlib-Only)
Features:
- Discovery/probe of available models before session pinning
- Per-model circuit breaker tracking failure counts (503/429/timeouts)
- Cooldown timer (60s) before half-open retry
- Read-only fallback ladder with hard turn caps
"""
import sys
import os
import fcntl
import json
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

T3_ROOT = Path(os.environ.get("T3_ROOT") or (Path.home() / "Library/Application Support/t3"))
STATE_FILE = Path(os.environ.get("T3_ROUTER_STATE_FILE") or (T3_ROOT / "state/t3_router_state.json"))
CIRCUIT_THRESHOLD = 3
COOLDOWN_SECONDS = 60
AUTH_COOLDOWN_SECONDS = 120
MAX_COOLDOWN_SECONDS = 3600
TIMEOUT_CODES = {408, 504}
TRANSIENT_CODES = {429, 502, 503} | TIMEOUT_CODES
AUTH_CODES = {401}

PRIMARY_MODEL = "gemini-3.8-flash-high"
FALLBACK_MODEL = "deepseek-v4.1-flash-free"

def load_state() -> dict:
    if not STATE_FILE.exists():
        return {
            "circuits": {
                PRIMARY_MODEL: {"failures": 0, "open_until": 0, "state": "CLOSED"},
                FALLBACK_MODEL: {"failures": 0, "open_until": 0, "state": "CLOSED"},
            },
            "stats": {"routed_primary": 0, "routed_fallback": 0, "tripped_count": 0},
        }
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("circuits"), dict):
            raise ValueError("router state missing circuits object")
        if not isinstance(data.get("stats"), dict):
            data["stats"] = {"routed_primary": 0, "routed_fallback": 0, "tripped_count": 0}
        for key in ("routed_primary", "routed_fallback", "tripped_count"):
            if isinstance(data["stats"].get(key), bool) or not isinstance(data["stats"].get(key), int):
                data["stats"][key] = 0
        return data
    except Exception as exc:
        sys.stderr.write(f"[ROUTER FAIL-CLOSED 78] Corrupt router state ({STATE_FILE}): {exc}\n")
        lock_until = time.time() + 3600
        return {
            "circuits": {
                PRIMARY_MODEL: {"failures": 999, "open_until": lock_until, "state": "OPEN"},
                FALLBACK_MODEL: {"failures": 999, "open_until": lock_until, "state": "OPEN"},
            },
            "stats": {"routed_primary": 0, "routed_fallback": 0, "tripped_count": 1},
        }

def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=STATE_FILE.parent, prefix=".t3_router_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, STATE_FILE)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise

@contextmanager
def state_lock():
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    lock_path = STATE_FILE.with_name(f".{STATE_FILE.name}.lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_f:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)

def clamp_cooldown(seconds: int | None, default: int) -> int:
    if seconds is None or seconds <= 0:
        return default
    if seconds > MAX_COOLDOWN_SECONDS:
        print(f"[ROUTER] Clamping cooldown {seconds}s to MAX_COOLDOWN_SECONDS ({MAX_COOLDOWN_SECONDS}s).")
        return MAX_COOLDOWN_SECONDS
    return seconds

def record_error(model: str, error_code: int, cooldown_seconds: int | None = None):
    with state_lock():
        state = load_state()
        circ = state["circuits"].setdefault(model, {"failures": 0, "open_until": 0, "state": "CLOSED"})
        if error_code in AUTH_CODES:
            wait = clamp_cooldown(cooldown_seconds, AUTH_COOLDOWN_SECONDS)
            circ["failures"] += 1
            circ["state"] = "OPEN"
            circ["open_until"] = time.time() + wait
            state["stats"]["tripped_count"] += 1
            print(f"[CIRCUIT OPENED] Model {model} hit auth error {error_code}. Cooldown {wait}s.")
        elif error_code == 429 and cooldown_seconds is not None:
            wait = clamp_cooldown(cooldown_seconds, COOLDOWN_SECONDS)
            circ["failures"] += 1
            circ["state"] = "OPEN"
            circ["open_until"] = time.time() + wait
            state["stats"]["tripped_count"] += 1
            print(f"[CIRCUIT OPENED] Model {model} exhausted quota (429). Cooldown {wait}s.")
        elif error_code in TRANSIENT_CODES:
            wait = clamp_cooldown(cooldown_seconds, COOLDOWN_SECONDS)
            circ["failures"] += 1
            if circ.get("state") == "HALF_OPEN" or circ["failures"] >= CIRCUIT_THRESHOLD:
                circ["state"] = "OPEN"
                circ["open_until"] = time.time() + wait
                state["stats"]["tripped_count"] += 1
                print(f"[CIRCUIT OPENED] Model {model} exceeded {CIRCUIT_THRESHOLD} errors (last {error_code}). Cooldown {wait}s.")
        save_state(state)

def record_success(model: str):
    with state_lock():
        state = load_state()
        circ = state["circuits"].setdefault(model, {"failures": 0, "open_until": 0, "state": "CLOSED"})
        circ["failures"] = 0
        circ["state"] = "CLOSED"
        circ["open_until"] = 0
        save_state(state)

def select_model(task_type: str = "mutation") -> dict:
    """
    Selects model based on task risk and circuit state.
    task_type: 'mutation' | 'read_only' | 'search'
    """
    with state_lock():
        state = load_state()
        primary = state["circuits"].get(PRIMARY_MODEL, {})
        now = time.time()

        # Check Primary Circuit
        if primary.get("state") == "OPEN":
            if now < primary.get("open_until", 0):
                print(f"[ROUTER] Primary {PRIMARY_MODEL} circuit is OPEN (cooldown active).")
                if task_type in ["read_only", "search"]:
                    fallback = state["circuits"].get(FALLBACK_MODEL, {})
                    if fallback.get("state") == "OPEN" and now < fallback.get("open_until", 0):
                        sys.stderr.write(f"[ROUTER HALT] Both primary and fallback circuits OPEN. Fail-closed.\n")
                        sys.exit(78)
                    state["stats"]["routed_fallback"] += 1
                    save_state(state)
                    return {"model": FALLBACK_MODEL, "mode": "fallback_read_only", "max_turns": 8}
                else:
                    # Fatal/Closed: Do not delegate mutation to unverified free tier
                    sys.stderr.write(f"[ROUTER HALT] Primary {PRIMARY_MODEL} unavailable and task requires mutation. Fail-closed.\n")
                    sys.exit(78)
            else:
                primary["state"] = "HALF_OPEN"
                primary["probe_until"] = now + 30
                state["circuits"][PRIMARY_MODEL] = primary
                save_state(state)
                print(f"[ROUTER] Primary {PRIMARY_MODEL} entering HALF-OPEN probe.")
        elif primary.get("state") == "HALF_OPEN" and now < primary.get("probe_until", 0):
            if task_type in ["read_only", "search"]:
                fallback = state["circuits"].get(FALLBACK_MODEL, {})
                if fallback.get("state") == "OPEN" and now < fallback.get("open_until", 0):
                    sys.stderr.write("[ROUTER HALT] Primary HALF-OPEN probe in flight and fallback OPEN. Fail-closed.\n")
                    sys.exit(78)
                state["stats"]["routed_fallback"] += 1
                save_state(state)
                return {"model": FALLBACK_MODEL, "mode": "fallback_read_only", "max_turns": 8}
            sys.stderr.write("[ROUTER HALT] Primary HALF-OPEN probe already in flight. Fail-closed.\n")
            sys.exit(78)

        state["stats"]["routed_primary"] += 1
        save_state(state)
        return {"model": PRIMARY_MODEL, "mode": "primary", "max_turns": None}


def probe_model(model: str):
    approved = {
        "gemini-3.8-flash-high",
        "deepseek-v4.1-flash-free",
        "gemini-helium",
        "gemini-4-neon",
        "gemini-4-hydrogen",
    }
    if model not in approved:
        sys.stderr.write(f"[ROUTER DENIED 83] Model '{model}' unavailable or unapproved at probe.\n")
        sys.exit(83)
    print(f"[ROUTER PROBE PASS] Model '{model}' in approved allowlist (static check; no live probe).")
    sys.exit(0)

def run_self_test() -> int:
    global STATE_FILE
    orig_state = STATE_FILE
    with tempfile.TemporaryDirectory() as tmpdir:
        STATE_FILE = Path(tmpdir) / "router_state.json"
        try:
            # 1. Transient errors (including 408/504) trip on threshold 3
            record_error(PRIMARY_MODEL, 408)
            record_error(PRIMARY_MODEL, 504)
            assert load_state()["circuits"][PRIMARY_MODEL]["state"] == "CLOSED"
            record_error(PRIMARY_MODEL, 503)
            st = load_state()["circuits"][PRIMARY_MODEL]
            assert st["state"] == "OPEN"
            assert 50 <= st["open_until"] - time.time() <= 65

            # 2. Read-only falls back while open; mutation exits 78
            fb = select_model("read_only")
            assert fb["model"] == FALLBACK_MODEL and fb["mode"] == "fallback_read_only"
            try:
                select_model("mutation")
                raise AssertionError("Expected SystemExit(78) for mutation with open circuit")
            except SystemExit as exc:
                assert exc.code == 78

            # 3. 401 auth failure trips immediately with short default cooldown (120s)
            record_success(PRIMARY_MODEL)
            record_error(PRIMARY_MODEL, 401)
            st = load_state()["circuits"][PRIMARY_MODEL]
            assert st["state"] == "OPEN"
            assert 110 <= st["open_until"] - time.time() <= 125

            # 4. Explicit quota cooldown on 429 trips immediately and clamps above MAX_COOLDOWN_SECONDS
            record_success(PRIMARY_MODEL)
            record_error(PRIMARY_MODEL, 429, cooldown_seconds=86400)
            st = load_state()["circuits"][PRIMARY_MODEL]
            assert st["state"] == "OPEN"
            assert 3590 <= st["open_until"] - time.time() <= 3605

            # 5. Concurrent 4-process read-modify-write stress test (zero lost updates under flock)
            record_success(PRIMARY_MODEL)
            env = os.environ.copy()
            env["T3_ROUTER_STATE_FILE"] = str(STATE_FILE)
            script_path = str(Path(__file__).resolve())
            workers = [
                subprocess.Popen(
                    [
                        sys.executable, "-c",
                        (
                            "import sys, subprocess; "
                            f"[subprocess.run([sys.executable, {script_path!r}, 'error', {PRIMARY_MODEL!r}, '503'], check=True) "
                            "for _ in range(5)]"
                        ),
                    ],
                    env=env,
                    stdout=subprocess.DEVNULL,
                )
                for _ in range(4)
            ]
            for w in workers:
                assert w.wait() == 0
            final_failures = load_state()["circuits"][PRIMARY_MODEL]["failures"]
            assert final_failures == 20, f"Lost update detected: expected 20 failures, got {final_failures}"

            # 6. Atomic temp files cleaned up
            assert list(Path(tmpdir).glob(".t3_router_*.tmp")) == []
        finally:
            STATE_FILE = orig_state
    print("PASS t3_router self-test")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(run_self_test())
    elif len(sys.argv) > 1 and sys.argv[1] == "error":
        model = sys.argv[2] if len(sys.argv) > 2 else PRIMARY_MODEL
        try:
            code = int(sys.argv[3]) if len(sys.argv) > 3 else 503
            cooldown = int(sys.argv[4]) if len(sys.argv) > 4 else None
        except ValueError:
            sys.stderr.write("Error: error_code and cooldown_seconds must be integers.\n")
            sys.exit(1)
        if cooldown is not None and cooldown <= 0:
            sys.stderr.write("Error: cooldown_seconds must be positive.\n")
            sys.exit(1)
        record_error(model, code, cooldown_seconds=cooldown)
    elif len(sys.argv) > 1 and sys.argv[1] == "success":
        model = sys.argv[2] if len(sys.argv) > 2 else PRIMARY_MODEL
        record_success(model)
    elif len(sys.argv) > 1 and sys.argv[1] == "probe":
        model = sys.argv[2] if len(sys.argv) > 2 else "unknown"
        probe_model(model)
    else:
        task = sys.argv[1] if len(sys.argv) > 1 else "mutation"
        if task not in {"mutation", "read_only", "search"}:
            sys.stderr.write(f"Error: Unknown router command or task_type '{task}'.\n")
            sys.exit(1)
        result = select_model(task)
        print(json.dumps(result, indent=2))
