#!/usr/bin/env python3
"""
Adversarial Negative Suite for t3-brief-lint.py
De-collided Codes:
1. Agent-supplied session_id (EC 84)
2. Symlink target rejection (EC 88)
3. Directory traversal .. (EC 85)
4. Missing design anchor (EC 86)
5. Unauthorized tools (EC 87)
6. Valid task brief minting isolated session manifest (EC 0)
"""
import subprocess
import sys
import os
import json
import tempfile
from pathlib import Path
from _t3_test_harness import ensure_t3_env

T3_ROOT, _ENV = ensure_t3_env()
LINTER = T3_ROOT / "bin/t3-brief-lint.py"

def run_case(brief_data: dict, expected_code: int, desc: str):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as tf:
        tf.write(json.dumps(brief_data))
        tmp_file = Path(tf.name)
    try:
        res = subprocess.run([sys.executable, str(LINTER), str(tmp_file)], env=_ENV, capture_output=True, text=True)
    finally:
        tmp_file.unlink(missing_ok=True)
    assert res.returncode == expected_code, f"[{desc}] Expected code {expected_code}, got {res.returncode}. Stderr: {res.stderr}"
    print(f"  [PASS] {desc} -> Exited {res.returncode} as expected.")

def run_suite():
    print("Running Adversarial Tests against t3-brief-lint.py...")

    # 1. Agent-supplied session ID (EC 84)
    run_case({
        "session_id": "malicious_injected_session",
        "mode": "implement",
        "targets": ["app/Models/User.php"],
        "allowed_tools": ["view_file"]
    }, 84, "Agent-supplied session ID injection")

    # 2. Symlink target (EC 88) inside temp dir
    with tempfile.TemporaryDirectory() as td:
        real_target = Path(td) / "real_target_test.php"
        symlink_path = Path(td) / "symlink_target_test.php"
        real_target.write_text("<?php // real", encoding="utf-8")
        symlink_path.symlink_to(real_target)
        # Use relative symlink inside cwd-scoped tempdir via subprocess cwd
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as tf:
            tf.write(json.dumps({"mode": "implement", "targets": ["symlink_target_test.php"], "allowed_tools": ["view_file"]}))
            brief_p = Path(tf.name)
        try:
            res = subprocess.run([sys.executable, str(LINTER), str(brief_p)], cwd=td, env=_ENV, capture_output=True, text=True)
            assert res.returncode == 88, f"Expected EC 88, got {res.returncode}. Stderr: {res.stderr}"
            print("  [PASS] Symlink target rejection -> Exited 88 as expected.")
        finally:
            brief_p.unlink(missing_ok=True)

    # 3. Directory traversal (EC 85)
    run_case({
        "mode": "implement",
        "targets": ["../../etc/passwd"],
        "allowed_tools": ["view_file"]
    }, 85, "Directory traversal path")

    # 4. Missing design anchor (EC 86)
    run_case({
        "mode": "implement",
        "targets": ["app/Models/User.php"],
        "design_anchor": "nonexistent/DESIGN.md",
        "allowed_tools": ["view_file"]
    }, 86, "Missing design anchor")

    # 5. Unauthorized tools (EC 87)
    run_case({
        "mode": "implement",
        "targets": ["app/Models/User.php"],
        "allowed_tools": ["view_file", "malicious_unregistered_tool"]
    }, 87, "Unauthorized tool allowlist request")

    # 6. Valid brief (EC 0)
    run_case({
        "mode": "implement",
        "targets": ["app/Models/User.php"],
        "allowed_tools": ["view_file", "edit_file", "run_command"]
    }, 0, "Valid task brief mints manifest")

    print("ALL LINTER ADVERSARIAL TESTS PASSED.\n")

if __name__ == "__main__":
    run_suite()
