#!/usr/bin/env python3
"""
Trusted Verification Receipt Executor (run_receipt.py)
Executes a verification command as a subprocess, captures stdout/stderr,
computes cryptographic digests, parses test results, and writes an execution-bound
verification-receipt.json and receipt-hash.txt.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


EMPTY_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

FORBIDDEN_DUMMY_COMMANDS = {
    "true", ":", "exit 0", "echo pass", "echo ok",
    "sleep 0", "test 1 -eq 1", "/usr/bin/true", "/bin/true",
}
ALLOWED_EXECUTABLES = {"python3", "python", "git", "shasum", "wc", "grep"}
ALLOWED_GIT_READONLY_SUBS = {"status", "diff", "rev-parse", "log", "show-ref", "ls-files"}
ALLOWED_PYTHON_FLAGS = {"--all", "--json", "--strict", "--self-test"}
ALLOWED_UNITTEST_FLAGS = {"-s", "-p", "-v", "-f", "-b", "-q", "-k", "--verbose", "--failfast", "--buffer"}
UNITTEST_DOTTED_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
UNITTEST_PATTERN_RE = re.compile(r"^[A-Za-z0-9_*?\[\].-]+$")
UNITTEST_FILTER_RE = re.compile(r"^[A-Za-z0-9_.*?\[\]-]+$")
FORBIDDEN_PYTHON_FLAGS = {"-c", "-m", "-e", "-O", "-OO", "-W", "-I", "-B", "-E", "-s", "-S", "-u", "-X"}
FORBIDDEN_SHELL_META = {";", "&", "|", "$", "`"}
EXPECTED_RULE_IDS = {
    "line_budget",
    "frontmatter",
    "modes",
    "boundary",
    "checklist",
    "punctuation",
    "pseudo_labels",
    "anti_slop",
    "completion_criteria",
    "references",
    "r13_anti_patterns",
    "r9_fuzzy_criteria",
    "graft_leak",
}
EXCLUDE_PATHSPECS = [".", ":(exclude).agents", ":(exclude)advisor_prompt.txt"]
DEFAULT_STATE_DIR = Path(".agents/state/verification-before-completion")


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_file_sha256(path: Path) -> str:
    return compute_sha256(path.read_bytes())


def atomic_write_bytes(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=dest.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def parse_linter_json(stdout_text: str) -> dict | None:
    json_start = stdout_text.find("{")
    if json_start == -1:
        return None
    try:
        parsed = json.loads(stdout_text[json_start:])
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def get_git_info(cwd: Path) -> tuple[str, str, str, str, int, bool]:
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=cwd,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        tree = subprocess.check_output(
            ["git", "rev-parse", "HEAD^{tree}"],
            cwd=cwd,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        status_out = subprocess.check_output(
            ["git", "status", "--porcelain", "--", *EXCLUDE_PATHSPECS],
            cwd=cwd,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        status_sha = compute_sha256(status_out.encode("utf-8"))
        diff_proc = subprocess.run(
            ["git", "diff", "--exit-code", "--", *EXCLUDE_PATHSPECS],
            cwd=cwd,
            capture_output=True,
        )
        diff_sha = compute_sha256(diff_proc.stdout)
        diff_exit = diff_proc.returncode
        worktree_clean = (status_sha == EMPTY_SHA and diff_sha == EMPTY_SHA and diff_exit == 0)
        return commit, tree, status_sha, diff_sha, diff_exit, worktree_clean
    except Exception:
        return "unknown", "unknown", "unknown", "unknown", 1, False


def verify_receipt(
    receipt_file: Path,
    hash_file: Path,
    stdout_file: Path,
    lc_file: Path,
    profile: str = "skill-lint",
) -> int:
    if profile not in {"skill-lint", "generic"}:
        print(f"VERIFY FAILED: unsupported profile: {profile!r}", file=sys.stderr)
        return 1
    if not receipt_file.is_file():
        print(f"VERIFY FAILED: receipt file not found: {receipt_file}", file=sys.stderr)
        return 1
    if not hash_file.is_file():
        print(f"VERIFY FAILED: hash file not found: {hash_file}", file=sys.stderr)
        return 1

    actual_receipt_hash = compute_file_sha256(receipt_file)
    expected_hash_parts = hash_file.read_text().strip().split(None, 1)
    if not expected_hash_parts:
        print(f"VERIFY FAILED: hash file empty: {hash_file}", file=sys.stderr)
        return 1
    expected_hash = expected_hash_parts[0]
    expected_filename = expected_hash_parts[1].strip() if len(expected_hash_parts) > 1 else ""
    if expected_filename and not expected_filename.endswith("verification-receipt.json"):
        print(f"VERIFY FAILED: hash file specifies invalid target filename: {expected_filename}", file=sys.stderr)
        return 1

    if actual_receipt_hash != expected_hash:
        print(
            f"VERIFY FAILED: receipt hash mismatch (actual {actual_receipt_hash} != recorded {expected_hash})",
            file=sys.stderr,
        )
        return 1

    try:
        receipt = json.loads(receipt_file.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"VERIFY FAILED: corrupt JSON in {receipt_file}: {exc}", file=sys.stderr)
        return 1
    if not isinstance(receipt, dict):
        print(f"VERIFY FAILED: receipt root must be a JSON object in {receipt_file}", file=sys.stderr)
        return 1

    # Schema Validation
    iso_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
    sha64_pattern = re.compile(r"^[0-9a-f]{64}$")
    sha40_pattern = re.compile(r"^[0-9a-f]{40}$")

    parsed_times: list[datetime] = []
    for tf in ["start_time_iso8601", "end_time_iso8601"]:
        val = receipt.get(tf)
        if not isinstance(val, str) or not iso_pattern.match(val):
            print(f"VERIFY FAILED: timestamp {tf} is not valid ISO-8601 with timezone: '{val}'", file=sys.stderr)
            return 1
        parsed_times.append(datetime.fromisoformat(val.replace("Z", "+00:00")))
    if parsed_times[1] < parsed_times[0]:
        print("VERIFY FAILED: end_time_iso8601 precedes start_time_iso8601", file=sys.stderr)
        return 1

    for hf in ["stdout_sha256", "stderr_sha256", "worktree_status_sha256", "worktree_diff_sha256"]:
        val = receipt.get(hf)
        if not isinstance(val, str) or not sha64_pattern.match(val):
            print(f"VERIFY FAILED: hash field {hf} is not a valid 64-hex SHA-256: '{val}'", file=sys.stderr)
            return 1

    for gf in ["git_commit", "git_tree"]:
        val = receipt.get(gf)
        if not isinstance(val, str) or not sha40_pattern.match(val):
            print(f"VERIFY FAILED: git field {gf} is not a valid 40-hex SHA-1: '{val}'", file=sys.stderr)
            return 1

    # Check exit code (reject booleans because isinstance(False, int) and False == 0)
    exit_val = receipt.get("exit_code")
    if isinstance(exit_val, bool) or exit_val != 0:
        print(f"VERIFY FAILED: recorded exit code is non-zero or invalid: {exit_val!r}", file=sys.stderr)
        return 1

    # Check dummy commands
    cmd = receipt.get("command", "")
    if not isinstance(cmd, str) or cmd.strip() in FORBIDDEN_DUMMY_COMMANDS:
        print(f"VERIFY FAILED: forbidden dummy command detected: '{cmd}'", file=sys.stderr)
        return 1

    # Check git commit freshness against live HEAD
    commit_sha = receipt.get("git_commit")
    cwd = Path.cwd()
    try:
        live_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=cwd,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception as exc:
        print(f"VERIFY FAILED: unable to resolve live HEAD: {exc}", file=sys.stderr)
        return 1
    if commit_sha != live_head:
        print(f"VERIFY FAILED: stale receipt commit ({commit_sha}) != live HEAD ({live_head})", file=sys.stderr)
        return 1

    # Check committed blob & disk linter SHA-256 (skill-lint profile)
    actual_linter_sha: str | None = None
    if profile == "skill-lint":
        linter_path = Path("skills/review-a-skill/scripts/lint_skill.py")
        actual_linter_sha = compute_file_sha256(linter_path) if linter_path.is_file() else None
        try:
            committed_linter_blob = subprocess.check_output(
                ["git", "cat-file", "-p", f"{commit_sha}:skills/review-a-skill/scripts/lint_skill.py"],
                cwd=cwd,
                stderr=subprocess.DEVNULL,
            )
            committed_linter_sha = compute_sha256(committed_linter_blob)
            if committed_linter_sha != receipt.get("linter_sha256"):
                print(
                    f"VERIFY FAILED: committed linter blob SHA-256 ({committed_linter_sha}) != receipt linter_sha256 ({receipt.get('linter_sha256')})",
                    file=sys.stderr,
                )
                return 1
            if committed_linter_sha != actual_linter_sha:
                print(
                    f"VERIFY FAILED: disk linter SHA-256 ({actual_linter_sha}) != committed linter blob SHA-256 ({committed_linter_sha})",
                    file=sys.stderr,
                )
                return 1
        except Exception as exc:
            print(f"VERIFY FAILED: failed reading committed linter blob from {commit_sha}: {exc}", file=sys.stderr)
            return 1

    # Check git tree cross-check against commit
    if commit_sha:
        try:
            expected_tree = subprocess.check_output(
                ["git", "rev-parse", f"{commit_sha}^{{tree}}"],
                cwd=cwd,
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            if receipt.get("git_tree") != expected_tree:
                print(
                    f"VERIFY FAILED: git tree divergence (commit tree {expected_tree} != receipt tree {receipt.get('git_tree')})",
                    file=sys.stderr,
                )
                return 1
        except Exception as exc:
            print(f"VERIFY FAILED: unable to rev-parse commit {commit_sha}: {exc}", file=sys.stderr)
            return 1

    # Live Working Tree Re-evaluation (F2 invariant)
    live_status_proc = subprocess.run(
        ["git", "status", "--porcelain", "--", *EXCLUDE_PATHSPECS],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if live_status_proc.returncode != 0:
        print(
            f"VERIFY FAILED: git status failed (rc={live_status_proc.returncode}): {live_status_proc.stderr.strip()}",
            file=sys.stderr,
        )
        return 1
    live_status_sha = compute_sha256(live_status_proc.stdout.encode("utf-8"))
    live_diff_proc = subprocess.run(
        ["git", "diff", "--exit-code", "--", *EXCLUDE_PATHSPECS],
        cwd=cwd,
        capture_output=True,
    )
    live_diff_sha = compute_sha256(live_diff_proc.stdout)
    live_diff_exit = live_diff_proc.returncode

    if live_status_sha != EMPTY_SHA or live_diff_sha != EMPTY_SHA or live_diff_exit != 0:
        print(
            f"VERIFY FAILED: live worktree is dirty! status_sha: {live_status_sha}, diff_exit: {live_diff_exit}",
            file=sys.stderr,
        )
        return 1

    if receipt.get("worktree_clean") is not True:
        print("VERIFY FAILED: receipt worktree_clean must be explicitly true.", file=sys.stderr)
        return 1

    if (
        receipt.get("worktree_status_sha256") != EMPTY_SHA
        or receipt.get("worktree_diff_sha256") != EMPTY_SHA
        or receipt.get("worktree_diff_exit") != 0
    ):
        print(
            "VERIFY FAILED: recorded worktree_clean inconsistent with recorded status/diff hashes",
            file=sys.stderr,
        )
        return 1
    if live_status_sha != receipt.get("worktree_status_sha256") or live_diff_sha != receipt.get("worktree_diff_sha256"):
        print("VERIFY FAILED: recorded worktree hashes do not match live worktree hashes", file=sys.stderr)
        return 1

    # Captured Log Re-read & Verification (F3)
    if not stdout_file.is_file():
        print(f"VERIFY FAILED: captured stdout file not found: {stdout_file}", file=sys.stderr)
        return 1
    actual_stdout_hash = compute_file_sha256(stdout_file)
    if actual_stdout_hash != receipt.get("stdout_sha256"):
        print(
            f"VERIFY FAILED: stdout hash mismatch (actual {actual_stdout_hash} != receipt {receipt.get('stdout_sha256')})",
            file=sys.stderr,
        )
        return 1

    if profile == "generic":
        print("=" * 70)
        print("VERIFY INVARIANT AUDIT (generic profile):")
        print(f"[PASS] sha256(verification-receipt.json) == expected ({actual_receipt_hash})")
        print("[PASS] recorded exit_code == 0")
        print(f"[PASS] git_commit matches live HEAD ({live_head})")
        print(f"[PASS] live worktree clean (status_sha == EMPTY_SHA, diff_exit == 0)")
        print(f"[PASS] stdout_sha256 matches captured log at {stdout_file} ({actual_stdout_hash})")
        print("=" * 70)
        print(f"RECEIPT VERIFIED: {receipt_file} (hash: {actual_receipt_hash}, exit_code: 0)")
        return 0

    # Discover live active skill directory count on disk (fail-closed minimum guard)
    skills_dir = cwd / "skills"
    if not skills_dir.is_dir():
        print(f"VERIFY FAILED: skills directory not found: {skills_dir}", file=sys.stderr)
        return 1
    expected_skill_dirs = {
        d.name for d in skills_dir.iterdir()
        if d.is_dir() and not d.name.startswith(".")
    }
    expected_skill_count = len(expected_skill_dirs)
    if expected_skill_count < 35:
        print(f"VERIFY FAILED: unexpected skill count {expected_skill_count} < 35", file=sys.stderr)
        return 1

    # Rules Schema and Counters Validation (S3, S4)
    rules = receipt.get("rules", [])
    if len(rules) != len(EXPECTED_RULE_IDS):
        print(
            f"VERIFY FAILED: rules array length {len(rules)} != {len(EXPECTED_RULE_IDS)}",
            file=sys.stderr,
        )
        return 1

    rule_ids = {r.get("id") for r in rules if isinstance(r, dict)}
    if rule_ids != EXPECTED_RULE_IDS:
        print(f"VERIFY FAILED: rule IDs {rule_ids} != expected set {EXPECTED_RULE_IDS}", file=sys.stderr)
        return 1

    rules_exec = set(receipt.get("rules_executed", []))
    if rules_exec != EXPECTED_RULE_IDS:
        print(f"VERIFY FAILED: rules_executed {rules_exec} != expected set {EXPECTED_RULE_IDS}", file=sys.stderr)
        return 1

    for r in rules:
        if not isinstance(r, dict):
            print("VERIFY FAILED: rule entry must be a JSON object", file=sys.stderr)
            return 1
        failed_val = r.get("failed")
        checked_val = r.get("checked")
        if isinstance(failed_val, bool) or not isinstance(failed_val, int) or failed_val != 0:
            print(f"VERIFY FAILED: rule '{r.get('id')}' has invalid or non-zero failed count {failed_val!r}", file=sys.stderr)
            return 1
        if isinstance(checked_val, bool) or not isinstance(checked_val, int) or checked_val != expected_skill_count:
            print(
                f"VERIFY FAILED: rule '{r.get('id')}' has checked count {checked_val!r} != {expected_skill_count}",
                file=sys.stderr,
            )
            return 1

    # Cross-check parsed stdout JSON against receipt rules, line_counts, and F0093 unmapped categories
    stdout_json = parse_linter_json(stdout_file.read_text(encoding="utf-8", errors="replace"))
    if stdout_json is None or stdout_json.get("rules") != rules or stdout_json.get("line_counts") != receipt.get("line_counts"):
        print("VERIFY FAILED: captured stdout JSON does not match receipt rules/line_counts", file=sys.stderr)
        return 1
    unmapped = stdout_json.get("unmapped_error_categories", {})
    if not isinstance(unmapped, dict) or any(v for v in unmapped.values()):
        print(f"VERIFY FAILED: unmapped linter error categories present: {unmapped}", file=sys.stderr)
        return 1

    # Line Counts Cross-Check into --verify (F4)
    if not lc_file.is_file():
        print(f"VERIFY FAILED: line-counts file not found: {lc_file}", file=sys.stderr)
        return 1
    actual_lc_sha = compute_file_sha256(lc_file)
    expected_lc_sha = receipt.get("line_counts_sha256")
    if not isinstance(expected_lc_sha, str) or not expected_lc_sha or actual_lc_sha != expected_lc_sha:
        print(
            f"VERIFY FAILED: line_counts_sha256 missing or mismatch (actual {actual_lc_sha} != receipt {expected_lc_sha!r})",
            file=sys.stderr,
        )
        return 1

    # Parse line-counts.txt and verify equality with receipt["line_counts"] and live disk
    parsed_counts: dict[str, int] = {}
    for line in lc_file.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and parts[1].startswith("skills/") and parts[1].endswith("/SKILL.md"):
            segs = parts[1].split("/")
            if len(segs) == 3:
                try:
                    parsed_counts[segs[1]] = int(parts[0])
                except ValueError:
                    pass

    receipt_line_counts = receipt.get("line_counts", {})
    if (
        len(receipt_line_counts) != expected_skill_count
        or len(parsed_counts) != expected_skill_count
        or set(receipt_line_counts.keys()) != expected_skill_dirs
        or set(parsed_counts.keys()) != expected_skill_dirs
    ):
        print(
            f"VERIFY FAILED: line counts count mismatch (receipt {len(receipt_line_counts)}, parsed {len(parsed_counts)} != {expected_skill_count})",
            file=sys.stderr,
        )
        return 1

    for sk_name, count in parsed_counts.items():
        if receipt_line_counts.get(sk_name) != count:
            print(f"VERIFY FAILED: line count divergence for {sk_name}: receipt {receipt_line_counts.get(sk_name)} != parsed {count}", file=sys.stderr)
            return 1
        if count > 250:
            print(f"VERIFY FAILED: skill {sk_name} exceeds line budget: {count} > 250", file=sys.stderr)
            return 1

    print("=" * 70)
    print("VERIFY INVARIANT AUDIT:")
    print(f"[PASS] receipt-hash.txt filename matches verification-receipt.json ({expected_filename})")
    print(f"[PASS] sha256(verification-receipt.json) == expected ({actual_receipt_hash})")
    print(f"[PASS] recorded exit_code == 0")
    print(f"[PASS] command is not dummy ({cmd})")
    print(f"[PASS] linter_sha256 committed blob matches disk and receipt ({actual_linter_sha})")
    print(f"[PASS] git rev-parse <git_commit>^{{tree}} == git_tree ({receipt.get('git_tree')})")
    print(f"[PASS] live worktree re-check is clean (status_sha == EMPTY_SHA, diff_exit == 0)")
    print(f"[PASS] worktree_clean <=> EMPTY_SHA ({EMPTY_SHA})")
    print(f"[PASS] rules array exactly matches expected {len(EXPECTED_RULE_IDS)} rule IDs with 0 failures across {expected_skill_count} skills")
    print(f"[PASS] rules_executed set matches rules array IDs")
    print(f"[PASS] stdout_sha256 matches captured log at {stdout_file} ({actual_stdout_hash})")
    print(f"[PASS] line_counts cross-checked against line-counts.txt ({expected_skill_count} targets verified <= 250, sha: {actual_lc_sha[:16]}...)")
    print("=" * 70)
    print(f"RECEIPT VERIFIED: {receipt_file} (hash: {actual_receipt_hash}, exit_code: 0)")
    return 0


def _is_safe_repo_rel_path(raw: str, repo_root: Path) -> bool:
    if not raw or "\x00" in raw or "\\" in raw:
        return False
    p = Path(raw)
    if p.is_absolute() or ".." in p.parts:
        return False
    root_resolved = repo_root.resolve()
    cur = root_resolved
    for part in p.parts:
        if part in {"", "."}:
            continue
        cur = cur / part
        if cur.is_symlink():
            return False
    try:
        return cur.resolve().is_relative_to(root_resolved)
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Trusted Verification Receipt Executor")
    parser.add_argument("--claim", help="Assertion claim text for receipt")
    parser.add_argument("--command", help="Command line to execute")
    parser.add_argument("--argv", help="Command argv array as JSON string")
    parser.add_argument("--out", default=".agents/state/verification-before-completion/verification-receipt.json", help="Path to write receipt JSON")
    parser.add_argument("--hash-out", default=".agents/state/verification-before-completion/receipt-hash.txt", help="Path to write receipt hash")
    parser.add_argument("--stdout-out", default=".agents/state/verification-before-completion/last-stdout.log", help="Path to write stdout log")
    parser.add_argument("--stderr-out", default=".agents/state/verification-before-completion/last-stderr.log", help="Path to write stderr log")
    parser.add_argument("--line-counts-file", default=".agents/state/verification-before-completion/line-counts.txt", help="Path to line counts file")
    parser.add_argument("--verify", action="store_true", help="Verify existing receipt integrity")
    parser.add_argument(
        "--profile",
        choices=("skill-lint", "generic"),
        default="skill-lint",
        help="Verification profile for --verify (default: skill-lint)",
    )
    parser.add_argument("--allow-noop", action="store_true", help="Allow no-op command")

    args = parser.parse_args()

    receipt_path = Path(args.out)
    hash_path = Path(args.hash_out)
    stdout_path = Path(args.stdout_out)
    stderr_path = Path(args.stderr_out)
    lc_path = Path(args.line_counts_file)

    cwd = Path.cwd().resolve()
    if args.verify:
        return verify_receipt(receipt_path, hash_path, stdout_path, lc_path, profile=args.profile)

    allowed_state = (cwd / DEFAULT_STATE_DIR).resolve()
    for out_p in (receipt_path, hash_path, stdout_path, stderr_path):
        resolved_out = (out_p if out_p.is_absolute() else (cwd / out_p)).resolve()
        if not resolved_out.is_relative_to(allowed_state):
            print(f"Error: Output path escapes {allowed_state}: {out_p}", file=sys.stderr)
            return 1

    if not args.command and not args.argv:
        print("Error: Either --command or --argv must be provided.", file=sys.stderr)
        return 1

    try:
        if args.argv:
            loaded_argv = json.loads(args.argv)
            if not isinstance(loaded_argv, list) or not all(isinstance(x, str) and x for x in loaded_argv):
                print("Error: --argv must be a JSON list of non-empty strings.", file=sys.stderr)
                return 1
            argv = loaded_argv
            cmd_str = " ".join(shlex.quote(a) for a in argv)
        else:
            cmd_str = args.command.strip()
            argv = shlex.split(cmd_str)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Error: Invalid command syntax: {exc}", file=sys.stderr)
        return 1

    if not argv:
        print("Error: Empty command cannot be executed.", file=sys.stderr)
        return 1

    # Executable allowlist enforcement
    base_exe = Path(argv[0]).name
    if base_exe not in ALLOWED_EXECUTABLES:
        print(f"Error: Executable '{base_exe}' is not in the trusted allowlist {ALLOWED_EXECUTABLES}.", file=sys.stderr)
        return 1

    resolved_exe = shutil.which(argv[0]) or argv[0]

    # Subcommand allowlist & argument security
    if base_exe == "git":
        if len(argv) < 2 or argv[1].startswith("-") or argv[1] not in ALLOWED_GIT_READONLY_SUBS:
            print(f"Error: Forbidden git flag or non-readonly subcommand: {argv[1:]}", file=sys.stderr)
            return 1
        for tok in argv[2:]:
            if tok.startswith(("--output", "--ext-diff", "--textconv")):
                print(f"Error: Forbidden git flag '{tok}' (file write or external driver prohibited).", file=sys.stderr)
                return 1
    elif base_exe in {"python3", "python"}:
        if len(argv) < 2:
            print("Error: python invocation requires a script path.", file=sys.stderr)
            return 1
        is_unittest = len(argv) >= 3 and argv[1] == "-m" and argv[2] == "unittest"
        if is_unittest:
            i = 3
            while i < len(argv):
                tok = argv[i]
                if tok.startswith("-"):
                    if tok not in ALLOWED_UNITTEST_FLAGS:
                        print(f"Error: Forbidden or unknown unittest flag '{tok}'. Permitted: {sorted(ALLOWED_UNITTEST_FLAGS)}", file=sys.stderr)
                        return 1
                    if tok in {"-s", "-p", "-k"}:
                        i += 1
                        if i >= len(argv):
                            print(f"Error: Flag '{tok}' requires an argument.", file=sys.stderr)
                            return 1
                        val = argv[i]
                        if tok == "-s" and not _is_safe_repo_rel_path(val, cwd):
                            print(f"Error: Unsafe unittest start directory '{val}'. Must stay inside repo root with no '..' or symlinks.", file=sys.stderr)
                            return 1
                        if tok == "-p" and ("/" in val or "\\" in val or ".." in val or not UNITTEST_PATTERN_RE.match(val)):
                            print(f"Error: Unsafe unittest pattern '{val}'.", file=sys.stderr)
                            return 1
                        if tok == "-k" and ("/" in val or "\\" in val or ".." in val or not UNITTEST_FILTER_RE.match(val)):
                            print(f"Error: Unsafe unittest filter '{val}'.", file=sys.stderr)
                            return 1
                elif tok != "discover":
                    is_dotted = bool(UNITTEST_DOTTED_RE.match(tok))
                    is_safe_py = tok.endswith(".py") and _is_safe_repo_rel_path(tok, cwd)
                    if not (is_dotted or is_safe_py):
                        print(f"Error: Invalid unittest target '{tok}'.", file=sys.stderr)
                        return 1
                i += 1
        else:
            for a in argv[1:]:
                if a in FORBIDDEN_PYTHON_FLAGS or (
                    a.startswith("-") and a[:2] in {"-c", "-m", "-W", "-X", "-O", "-I", "-B", "-E", "-s", "-S", "-u"}
                ):
                    print(f"Error: Inline execution flag '{a}' is forbidden. Only script paths under the workspace are permitted.", file=sys.stderr)
                    return 1
            if not (argv[1].endswith(".py") and _is_safe_repo_rel_path(argv[1], cwd) and (cwd / argv[1]).is_file()):
                print(f"Error: python script target '{argv[1]}' must be an existing repo-relative .py file with no symlinks.", file=sys.stderr)
                return 1
            for a in argv[2:]:
                if a.startswith("-") and a not in ALLOWED_PYTHON_FLAGS:
                    print(f"Error: Forbidden or unknown argument '{a}' passed to python. Permitted: {ALLOWED_PYTHON_FLAGS}", file=sys.stderr)
                    return 1

    # Shell metacharacter check
    for arg in argv:
        for char in FORBIDDEN_SHELL_META:
            if char in arg:
                print(f"Error: Forbidden shell metacharacter '{char}' detected in argument '{arg}'.", file=sys.stderr)
                return 1

    if not args.allow_noop and cmd_str in FORBIDDEN_DUMMY_COMMANDS:
        print(f"Error: Forbidden dummy command '{cmd_str}' rejected by executor.", file=sys.stderr)
        return 1

    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    hash_path.parent.mkdir(parents=True, exist_ok=True)
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stderr_path.parent.mkdir(parents=True, exist_ok=True)

    commit, tree, status_sha, diff_sha, diff_exit, worktree_clean = get_git_info(cwd)

    linter_path = Path("skills/review-a-skill/scripts/lint_skill.py")
    linter_sha = compute_file_sha256(linter_path) if linter_path.is_file() else None

    start_iso = datetime.now(timezone.utc).isoformat()
    proc = subprocess.run(argv, capture_output=True, timeout=300)
    end_iso = datetime.now(timezone.utc).isoformat()

    atomic_write_bytes(stdout_path, proc.stdout)
    atomic_write_bytes(stderr_path, proc.stderr)

    stdout_hash = compute_sha256(proc.stdout)
    stderr_hash = compute_sha256(proc.stderr)

    stdout_text = proc.stdout.decode("utf-8", errors="replace")
    stderr_text = proc.stderr.decode("utf-8", errors="replace")
    combined_text = f"{stdout_text}\n{stderr_text}"
    linter_data = parse_linter_json(stdout_text)

    effective_rc = proc.returncode
    zero_target_err = b""
    line_counts = {}
    if linter_data:
        passed_count = linter_data.get("targets_passed", 0)
        failed_count = linter_data.get("targets_failed", 0)
        rules = linter_data.get("rules", [])
        rules_executed = linter_data.get("rules_executed", [])
        line_counts = linter_data.get("line_counts", {})
        if linter_data.get("targets_checked", passed_count + failed_count) == 0:
            passed_count, failed_count, effective_rc = 0, 1, 1
            zero_target_err = b"Error: Linter checked 0 targets. Fail-closed.\n"
    else:
        lint_match = re.search(r"Summary:\s*(\d+)\s*targets checked\.\s*(\d+)\s*errors", stdout_text)
        ran_match = re.search(r"(?m)^Ran\s+(\d+)\s+tests?\b", combined_text)
        if lint_match:
            total = int(lint_match.group(1))
            errors = int(lint_match.group(2))
            if total == 0:
                passed_count, failed_count, effective_rc = 0, 1, 1
                zero_target_err = b"Error: Linter checked 0 targets. Fail-closed.\n"
            else:
                passed_count, failed_count = total - errors, errors
        elif ran_match:
            ran_total = int(ran_match.group(1))
            if ran_total == 0:
                passed_count, failed_count, effective_rc = 0, 1, 1
                zero_target_err = b"Error: Test command executed 0 tests (Ran 0 tests). Fail-closed.\n"
            elif proc.returncode == 0:
                passed_count, failed_count = ran_total, 0
            else:
                passed_count, failed_count = 0, ran_total
        elif proc.returncode == 0:
            passed_count, failed_count = 1, 0
        else:
            passed_count, failed_count = 0, 1
        rules = []
        rules_executed = []

    lc_sha = compute_file_sha256(lc_path) if lc_path.is_file() else None

    claim_text = args.claim or (
        f"argv={argv} exited {effective_rc}; "
        f"{passed_count} targets passed; "
        f"rules length {len(rules)} with failed {failed_count}; "
        f"worktree_clean {worktree_clean}; "
        f"git_tree {tree}"
    )

    receipt_payload = {
        "claim": claim_text,
        "command": cmd_str,
        "argv": argv,
        "argv0_resolved": resolved_exe,
        "cwd": str(cwd),
        "git_commit": commit,
        "git_tree": tree,
        "worktree_clean": worktree_clean,
        "worktree_diff_exit": diff_exit,
        "worktree_status_sha256": status_sha,
        "worktree_diff_sha256": diff_sha,
        "linter_sha256": linter_sha,
        "line_counts_sha256": lc_sha,
        "rules": rules,
        "rules_executed": rules_executed,
        "line_counts": line_counts,
        "stdout_capture_path": str(stdout_path.as_posix()),
        "start_time_iso8601": start_iso,
        "end_time_iso8601": end_iso,
        "exit_code": effective_rc,
        "stdout_sha256": stdout_hash,
        "stderr_sha256": stderr_hash,
        "test_count_passed": passed_count,
        "test_count_failed": failed_count,
    }

    receipt_json_bytes = (json.dumps(receipt_payload, indent=2) + "\n").encode("utf-8")
    atomic_write_bytes(receipt_path, receipt_json_bytes)

    receipt_sha = compute_sha256(receipt_json_bytes)
    atomic_write_bytes(hash_path, f"{receipt_sha}  {receipt_path.as_posix()}\n".encode("utf-8"))

    print(f"EXECUTED: {cmd_str}")
    print(f"EXIT CODE: {effective_rc} (passed: {passed_count}, failed: {failed_count})")
    print(f"STDOUT SHA256: {stdout_hash}")
    print(f"RECEIPT WRITTEN: {receipt_path} (hash: {receipt_sha})")

    # Mirror child process stdout to terminal
    sys.stdout.buffer.write(proc.stdout)
    sys.stderr.buffer.write(proc.stderr + zero_target_err)

    return effective_rc


if __name__ == "__main__":
    sys.exit(main())
