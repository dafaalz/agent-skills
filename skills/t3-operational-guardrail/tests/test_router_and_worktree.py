#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

from _t3_test_harness import ensure_t3_env

T3_ROOT, _ENV = ensure_t3_env()
T3_BIN = T3_ROOT / "bin"
ROUTER = T3_BIN / "t3_router.py"
WORKTREE = T3_BIN / "t3_worktree_queue.py"

def test_router():
    print("Testing t3_router.py circuit breaker...")
    subprocess.run([sys.executable, str(ROUTER), "success"], env=_ENV, check=True)
    try:
        res = subprocess.run([sys.executable, str(ROUTER), "mutation"], env=_ENV, capture_output=True, text=True, check=True)
        assert "gemini-3.8-flash-high" in res.stdout, "Default route must be primary"

        for _ in range(3):
            subprocess.run([sys.executable, str(ROUTER), "error", "gemini-3.8-flash-high", "503"], env=_ENV, check=True)

        res = subprocess.run([sys.executable, str(ROUTER), "read_only"], env=_ENV, capture_output=True, text=True, check=True)
        assert "deepseek-v4.1-flash-free" in res.stdout, "Read-only must fallback to deepseek when circuit open"

        res = subprocess.run([sys.executable, str(ROUTER), "mutation"], env=_ENV, capture_output=True, text=True)
        assert res.returncode == 78, f"Expected 78 fail-closed on mutation during open circuit, got {res.returncode}"
        print("  [PASS] Router Circuit Breaker tripped and failed closed as expected.")
    finally:
        subprocess.run([sys.executable, str(ROUTER), "success"], env=_ENV, check=False)

def test_worktree_queue():
    print("Testing t3_worktree_queue.py lock and conflict policy...")
    try:
        subprocess.run([sys.executable, str(WORKTREE), "register", "session_A", "user_model", "app/Models/User.php"], env=_ENV, check=True)
        res = subprocess.run([sys.executable, str(WORKTREE), "register", "session_B", "user_auth", "app/Models/User.php"], env=_ENV, capture_output=True, text=True)
        assert res.returncode == 81, f"Expected 81 queue conflict on overlapping targets, got {res.returncode}"
        print("  [PASS] Worktree Queue locks and collision prevention verified.")
    finally:
        subprocess.run([sys.executable, str(WORKTREE), "release", "session_A"], env=_ENV, check=False)

if __name__ == "__main__":
    test_router()
    test_worktree_queue()
    print("ALL ROUTER & WORKTREE TESTS PASSED.")
