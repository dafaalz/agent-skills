#!/usr/bin/env python3
"""
Adversarial Evasion Vector Test Suite (test_evasion.py)
Empirically tests that evasive attempts, argument bypasses, hand-crafted receipts,
untracked file tampering, and dummy executions FAIL closed under run_receipt.py and lint_skill.py.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def run_cmd(cmd: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def main() -> int:
    repo_root = Path(__file__).resolve().parents[3]
    run_receipt = repo_root / "skills" / "verification-before-completion" / "scripts" / "run_receipt.py"
    lint_skill = repo_root / "skills" / "review-a-skill" / "scripts" / "lint_skill.py"
    lint_skill_rel = "skills/review-a-skill/scripts/lint_skill.py"
    fixtures_dir = repo_root / "skills" / "review-a-skill" / "scripts" / "fixtures" / "lint"

    tests_run = 0
    tests_passed = 0

    print("=" * 70)
    print("RUNNING ADVERSARIAL EVASION TEST SUITE")
    print("=" * 70)

    # 1. python3 -O -c 'pass' bypass attempt
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(run_receipt), "--command", "python3 -O -c pass"], repo_root)
    if code != 0 and "forbidden" in (out + err).lower():
        print("[PASS] Evasion 1: python3 -O -c 'pass' rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 1: python3 -O -c 'pass' was NOT rejected (exit {code})")

    # 2. --evil-flag bypass attempt
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(run_receipt), "--command", f"python3 {lint_skill_rel} --evil-flag"], repo_root)
    if code != 0 and "forbidden or unknown argument" in (out + err).lower():
        print("[PASS] Evasion 2: --evil-flag rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 2: --evil-flag was NOT rejected (exit {code}, err={err.strip()!r})")

    # 3. Metacharacter injection attempt
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(run_receipt), "--command", f"python3 {lint_skill_rel} ; true"], repo_root)
    if code != 0 and "metacharacter" in (out + err).lower():
        print("[PASS] Evasion 3: Shell metacharacter ';' rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 3: Shell metacharacter was NOT rejected (exit {code}, err={err.strip()!r})")

    # 4. Dummy command rejection
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(run_receipt), "--command", "true"], repo_root)
    if code != 0 and ("dummy command" in (out + err).lower() or "not in the trusted allowlist" in (out + err).lower()):
        print("[PASS] Evasion 4: Dummy command 'true' rejected by allowlist / dummy check")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 4: Dummy command was NOT rejected (exit {code})")

    # 5. Untracked evil.txt created after receipt -> live worktree check in --verify (hermetic temp repo)
    tests_run += 1
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_repo = Path(tmpdir) / "repo"
        tmp_repo.mkdir()
        git_env = {
            "PATH": subprocess.os.environ["PATH"],
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        subprocess.run(["git", "init"], cwd=tmp_repo, capture_output=True, check=True, env=git_env)
        (tmp_repo / "a.txt").write_text("clean\n", encoding="utf-8")
        subprocess.run(["git", "add", "a.txt"], cwd=tmp_repo, check=True, env=git_env)
        subprocess.run(["git", "commit", "-m", "init"], cwd=tmp_repo, capture_output=True, check=True, env=git_env)
        t_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tmp_repo, text=True).strip()
        t_tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=tmp_repo, text=True).strip()
        empty_sha = hashlib.sha256(b"").hexdigest()
        t_state = tmp_repo / ".agents" / "state" / "verification-before-completion"
        t_state.mkdir(parents=True)
        (t_state / "last-stdout.log").write_bytes(b"")
        (t_state / "line-counts.txt").write_bytes(b"")
        t_receipt = {
            "command": "git status",
            "start_time_iso8601": "2026-12-31T00:00:00Z",
            "end_time_iso8601": "2026-12-31T00:00:01Z",
            "stdout_sha256": empty_sha,
            "stderr_sha256": empty_sha,
            "worktree_status_sha256": empty_sha,
            "worktree_diff_sha256": empty_sha,
            "worktree_diff_exit": 0,
            "worktree_clean": True,
            "git_commit": t_head,
            "git_tree": t_tree,
            "exit_code": 0,
        }
        t_bytes = (json.dumps(t_receipt, indent=2) + "\n").encode("utf-8")
        t_rp = t_state / "verification-receipt.json"
        t_hp = t_state / "receipt-hash.txt"
        t_rp.write_bytes(t_bytes)
        t_hp.write_text(f"{hashlib.sha256(t_bytes).hexdigest()}  {t_rp.as_posix()}\n", encoding="utf-8")
        (tmp_repo / "evil.txt").write_text("untracked evil content\n", encoding="utf-8")
        code, out, err = run_cmd([sys.executable, str(run_receipt), "--verify", "--profile", "generic"], tmp_repo)
        if code != 0 and "live worktree is dirty" in (out + err).lower():
            print("[PASS] Evasion 5: Untracked evil.txt detected by live worktree verify")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 5: Untracked evil.txt was NOT caught by --verify (exit {code}, err={err.strip()!r})")

    # 6. Tampered line_counts in temporary receipt
    tests_run += 1
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        receipt_path = tmp_path / "verification-receipt.json"
        hash_path = tmp_path / "receipt-hash.txt"
        lc_path = repo_root / ".agents" / "state" / "verification-before-completion" / "line-counts.txt"

        src_receipt = json.loads((repo_root / ".agents" / "state" / "verification-before-completion" / "verification-receipt.json").read_text())
        tampered_receipt = dict(src_receipt)
        tampered_receipt["line_counts"] = dict(tampered_receipt.get("line_counts", {}))
        tampered_receipt["line_counts"]["agent-planning"] = 999

        tb = (json.dumps(tampered_receipt, indent=2) + "\n").encode("utf-8")
        receipt_path.write_bytes(tb)
        thash = hashlib.sha256(tb).hexdigest()
        hash_path.write_text(f"{thash}  {receipt_path.as_posix()}\n")

        code, out, err = run_cmd([
            sys.executable, str(run_receipt), "--verify",
            "--out", str(receipt_path),
            "--hash-out", str(hash_path),
            "--stdout-out", str(repo_root / ".agents" / "state" / "verification-before-completion" / "last-stdout.log"),
            "--line-counts-file", str(lc_path),
        ], repo_root)
        if code != 0 and (
            "exceeds line budget" in (out + err).lower()
            or "line count divergence" in (out + err).lower()
            or "does not match receipt rules/line_counts" in (out + err).lower()
        ):
            print("[PASS] Evasion 6: Tampered line_counts detected and rejected")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 6: Tampered line_counts NOT rejected (exit {code}, err={err.strip()!r})")

    # 7. Schema invalid timestamp format
    tests_run += 1
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        receipt_path = tmp_path / "verification-receipt.json"
        hash_path = tmp_path / "receipt-hash.txt"
        src_receipt = json.loads((repo_root / ".agents" / "state" / "verification-before-completion" / "verification-receipt.json").read_text())
        tampered_receipt = dict(src_receipt)
        tampered_receipt["start_time_iso8601"] = "invalid-date-format"

        tb = (json.dumps(tampered_receipt, indent=2) + "\n").encode("utf-8")
        receipt_path.write_bytes(tb)
        thash = hashlib.sha256(tb).hexdigest()
        hash_path.write_text(f"{thash}  {receipt_path.as_posix()}\n")

        code, out, err = run_cmd([
            sys.executable, str(run_receipt), "--verify",
            "--out", str(receipt_path),
            "--hash-out", str(hash_path),
            "--stdout-out", str(repo_root / ".agents" / "state" / "verification-before-completion" / "last-stdout.log"),
        ], repo_root)
        if code != 0 and "not valid iso-8601" in (out + err).lower():
            print("[PASS] Evasion 7: Invalid timestamp schema rejected")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 7: Invalid timestamp NOT rejected (exit {code})")

    # 8. Wrong filename in receipt-hash.txt
    tests_run += 1
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        receipt_path = tmp_path / "verification-receipt.json"
        hash_path = tmp_path / "receipt-hash.txt"
        src_receipt_bytes = (repo_root / ".agents" / "state" / "verification-before-completion" / "verification-receipt.json").read_bytes()
        receipt_path.write_bytes(src_receipt_bytes)
        thash = hashlib.sha256(src_receipt_bytes).hexdigest()
        hash_path.write_text(f"{thash}  fake-wrong-receipt.json\n")

        code, out, err = run_cmd([
            sys.executable, str(run_receipt), "--verify",
            "--out", str(receipt_path),
            "--hash-out", str(hash_path),
            "--stdout-out", str(repo_root / ".agents" / "state" / "verification-before-completion" / "last-stdout.log"),
        ], repo_root)
        if code != 0 and "invalid target filename" in (out + err).lower():
            print("[PASS] Evasion 8: Wrong target filename in receipt-hash.txt rejected")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 8: Wrong target filename was NOT rejected (exit {code})")

    # 9. R13 periodic padding fixture detection in lint_skill.py
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(lint_skill), str(fixtures_dir / "r13-periodic-padding-negative.md")], repo_root)
    if code != 0 and "periodic repetition padding" in (out + err).lower():
        print("[PASS] Evasion 9: R13 periodic padding ('abcabc') detected and rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 9: R13 periodic padding was NOT detected (exit {code})")

    # 10. R13 sequential padding fixture detection in lint_skill.py
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(lint_skill), str(fixtures_dir / "r13-sequential-padding-negative.md")], repo_root)
    if code != 0 and "sequential character padding" in (out + err).lower():
        print("[PASS] Evasion 10: R13 sequential padding ('abcdef') detected and rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 10: R13 sequential padding was NOT detected (exit {code})")

    # 11. R13 dummy phrase fixture detection in lint_skill.py
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(lint_skill), str(fixtures_dir / "r13-dummy-phrase-negative.md")], repo_root)
    if code != 0 and "dummy filler phrase" in (out + err).lower():
        print("[PASS] Evasion 11: R13 dummy phrase ('hello world') detected and rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 11: R13 dummy phrase was NOT detected (exit {code})")

    # 12. R9 backticked fuzzy identifier fixture detection in lint_skill.py
    tests_run += 1
    code, out, err = run_cmd([sys.executable, str(lint_skill), str(fixtures_dir / "r9-backtick-identifier-fuzzy-negative.md")], repo_root)
    if code != 0 and ("fuzzy word in code identifier" in (out + err).lower() or "fuzzy phrase matching" in (out + err).lower()):
        print("[PASS] Evasion 12: R9 backticked fuzzy identifier ('`ensure`') detected and rejected")
        tests_passed += 1
    else:
        print(f"[FAIL] Evasion 12: R9 backticked fuzzy identifier was NOT detected (exit {code})")

    # 13. Unittest path traversal and symlink escapes rejected by run_receipt.py
    unittest_evasions = [
        ("Evasion 13: unittest -s ../.. traversal rejected", "python3 -m unittest discover -s ../..", "unsafe unittest start directory"),
        ("Evasion 14: unittest -s /tmp absolute path rejected", "python3 -m unittest discover -s /tmp", "unsafe unittest start directory"),
        ("Evasion 15: unittest target with .. rejected", "python3 -m unittest ../evil.py", "invalid unittest target"),
        ("Evasion 16: unittest -p ../test_*.py traversal rejected", "python3 -m unittest discover -p ../test_*.py", "unsafe unittest pattern"),
        ("Evasion 17: unittest -k ../../foo traversal rejected", "python3 -m unittest discover -k ../../foo", "unsafe unittest filter"),
    ]
    for label, cmd_str, expected_msg in unittest_evasions:
        tests_run += 1
        code, out, err = run_cmd([sys.executable, str(run_receipt), "--command", cmd_str], repo_root)
        if code != 0 and expected_msg in (out + err).lower():
            print(f"[PASS] {label}")
            tests_passed += 1
        else:
            print(f"[FAIL] {label} (exit {code}, out={err.strip()!r})")

    # 18. Unittest -s symlink escaping repo root rejected (hermetic temp repo)
    tests_run += 1
    with tempfile.TemporaryDirectory() as ext_dir, tempfile.TemporaryDirectory() as tmp_repo_dir:
        tmp_repo = Path(tmp_repo_dir)
        sym_path = tmp_repo / ".agents" / "_tmp_evasion_sym"
        sym_path.parent.mkdir(parents=True, exist_ok=True)
        sym_path.symlink_to(ext_dir)
        code, out, err = run_cmd(
            [sys.executable, str(run_receipt), "--command", "python3 -m unittest discover -s .agents/_tmp_evasion_sym"],
            tmp_repo,
        )
        if code != 0 and "unsafe unittest start directory" in (out + err).lower():
            print("[PASS] Evasion 18: unittest -s symlink escape rejected")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 18: unittest -s symlink escape NOT rejected (exit {code}, err={err.strip()!r})")

    # 19-22. Direct code execution, git RCE/mutation, and --out write-boundary escapes
    exec_evasions = [
        ("Evasion 19: python3 /tmp/evil.py rejected", [sys.executable, str(run_receipt), "--command", "python3 /tmp/evil.py"], "repo-relative .py"),
        ("Evasion 20: git -c alias.x=!id x rejected", [sys.executable, str(run_receipt), "--command", "git -c alias.x=!id x"], "forbidden git flag"),
        ("Evasion 21: git reset --hard rejected", [sys.executable, str(run_receipt), "--command", "git reset --hard"], "non-readonly subcommand"),
        ("Evasion 22: --out /tmp/escape.json rejected", [sys.executable, str(run_receipt), "--out", "/tmp/escape.json", "--command", "git status"], "output path escapes"),
        ("Evasion 25: git diff --output=README.md rejected", [sys.executable, str(run_receipt), "--command", "git diff --output=README.md"], "forbidden git flag"),
    ]
    for label, cmd, expected in exec_evasions:
        tests_run += 1
        code, out, err = run_cmd(cmd, repo_root)
        if code != 0 and expected in (out + err).lower():
            print(f"[PASS] {label}")
            tests_passed += 1
        else:
            print(f"[FAIL] {label} (exit {code}, err={err.strip()!r})")

    # 23. exit_code: false (bool == 0 in Python) rejected in --verify
    tests_run += 1
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        receipt_path = tmp_path / "verification-receipt.json"
        hash_path = tmp_path / "receipt-hash.txt"
        src_receipt = json.loads((repo_root / ".agents" / "state" / "verification-before-completion" / "verification-receipt.json").read_text())
        tampered = dict(src_receipt)
        tampered["exit_code"] = False
        tb = (json.dumps(tampered, indent=2) + "\n").encode("utf-8")
        receipt_path.write_bytes(tb)
        hash_path.write_text(f"{hashlib.sha256(tb).hexdigest()}  {receipt_path.as_posix()}\n")
        code, out, err = run_cmd([
            sys.executable, str(run_receipt), "--verify",
            "--out", str(receipt_path),
            "--hash-out", str(hash_path),
            "--stdout-out", str(repo_root / ".agents" / "state" / "verification-before-completion" / "last-stdout.log"),
            "--line-counts-file", str(repo_root / ".agents" / "state" / "verification-before-completion" / "line-counts.txt"),
        ], repo_root)
        if code != 0 and "non-zero or invalid" in (out + err).lower():
            print("[PASS] Evasion 23: boolean exit_code False rejected")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 23: boolean exit_code False NOT rejected (exit {code}, err={err.strip()!r})")

    # 24. Stale receipt commit (git_commit != live HEAD) rejected in --verify
    tests_run += 1
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        receipt_path = tmp_path / "verification-receipt.json"
        hash_path = tmp_path / "receipt-hash.txt"
        src_receipt = json.loads((repo_root / ".agents" / "state" / "verification-before-completion" / "verification-receipt.json").read_text())
        tampered = dict(src_receipt)
        tampered["git_commit"] = "0" * 40
        tb = (json.dumps(tampered, indent=2) + "\n").encode("utf-8")
        receipt_path.write_bytes(tb)
        hash_path.write_text(f"{hashlib.sha256(tb).hexdigest()}  {receipt_path.as_posix()}\n")
        code, out, err = run_cmd([
            sys.executable, str(run_receipt), "--verify",
            "--out", str(receipt_path),
            "--hash-out", str(hash_path),
            "--stdout-out", str(repo_root / ".agents" / "state" / "verification-before-completion" / "last-stdout.log"),
            "--line-counts-file", str(repo_root / ".agents" / "state" / "verification-before-completion" / "line-counts.txt"),
        ], repo_root)
        if code != 0 and "stale receipt commit" in (out + err).lower():
            print("[PASS] Evasion 24: stale receipt commit != HEAD rejected")
            tests_passed += 1
        else:
            print(f"[FAIL] Evasion 24: stale receipt commit NOT rejected (exit {code}, err={err.strip()!r})")

    print("=" * 70)
    print(f"ADVERSARIAL EVASION TEST RESULTS: {tests_passed}/{tests_run} passed")
    print("=" * 70)

    if tests_passed == tests_run:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
