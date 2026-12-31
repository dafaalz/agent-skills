#!/usr/bin/env python3
"""Enforce the Validator Independence Rule across staged, ranged, or GitHub event commits."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKILL_RE = re.compile(r"^skills/[^/]+/(SKILL\.md|references/.*\.md)$")
VALIDATOR_RE = re.compile(
    r"^(skills/review-a-skill/scripts/|skills/[^/]+/tests/|tests/|evals/graders/|"
    r"scripts/check_validator_independence\.py$|"
    r"scripts/verify_skills\.py$|\.github/workflows/validate\.yml$|"
    r"skills/[^/]+/fixtures/.*\.(test|spec)\.(ts|js|cjs|mjs)$|"
    r"skills/[^/]+/scripts/(.*lint[^/]*\.py|validate[^/]*|verify_[^/]*\.(py|sh)|"
    r"test_[^/]*\.py|unslop_rules\.py|run_receipt\.py|package_prompt\.py|audit_response\.py|"
    r"report-schema\.json)$)"
)
ZERO_SHA_RE = re.compile(r"^0{40}$")


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def _check_paths(label: str, paths: list[str]) -> bool:
    has_skill = any(SKILL_RE.search(p) for p in paths)
    has_val = any(VALIDATOR_RE.search(p) for p in paths)
    if has_skill and has_val:
        print(
            f"ERROR: Validator Independence violation in {label}: {paths}",
            file=sys.stderr,
        )
        return False
    return True


def check_staged(cwd: Path) -> int:
    res = _run_git(["diff", "--cached", "--name-only", "--no-renames"], cwd)
    if res.returncode != 0:
        print(f"ERROR: git diff --cached failed: {res.stderr.strip()}", file=sys.stderr)
        return 1
    staged = [line.strip() for line in res.stdout.splitlines() if line.strip()]
    if not staged:
        return 0
    return 0 if _check_paths("staged changes", staged) else 1


def check_commits(commits: list[str], cwd: Path) -> int:
    if not commits:
        print("ERROR: Zero commits resolved for Validator Independence check.", file=sys.stderr)
        return 1
    violations = 0
    for sha in commits:
        parents_res = _run_git(["rev-list", "--parents", "-n", "1", sha], cwd)
        if parents_res.returncode != 0:
            print(f"ERROR: git rev-list --parents failed for {sha}: {parents_res.stderr.strip()}", file=sys.stderr)
            return 1
        tokens = parents_res.stdout.strip().split()
        is_merge = len(tokens) > 2
        diff_args = (
            ["diff-tree", "--cc", "--no-commit-id", "--name-only", "--no-renames", "-r", sha]
            if is_merge
            else ["diff-tree", "--root", "--no-commit-id", "--name-only", "--no-renames", "-r", sha]
        )
        diff_res = _run_git(diff_args, cwd)
        if diff_res.returncode != 0:
            print(f"ERROR: git diff-tree failed for {sha}: {diff_res.stderr.strip()}", file=sys.stderr)
            return 1
        changed = [line.strip() for line in diff_res.stdout.splitlines() if line.strip()]
        if not _check_paths(f"commit {sha}", changed):
            violations += 1
    if violations:
        return 1
    print(f"PASS Validator Independence across {len(commits)} commits")
    return 0


def check_range(base_sha: str, head_sha: str, cwd: Path) -> int:
    rev = _run_git(["rev-list", f"{base_sha}..{head_sha}"], cwd)
    if rev.returncode != 0:
        print(f"ERROR: git rev-list {base_sha}..{head_sha} failed: {rev.stderr.strip()}", file=sys.stderr)
        return 1
    commits = [line.strip() for line in rev.stdout.splitlines() if line.strip()]
    return check_commits(commits, cwd)


def check_github_event(cwd: Path) -> int:
    event_name = os.environ.get("GITHUB_EVENT_NAME", "")
    event_path_str = os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_name or not event_path_str:
        print("ERROR: GITHUB_EVENT_NAME and GITHUB_EVENT_PATH are required for --github-event.", file=sys.stderr)
        return 1
    event_path = Path(event_path_str)
    try:
        event = json.loads(event_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: Failed to read GITHUB_EVENT_PATH ({event_path}): {exc}", file=sys.stderr)
        return 1
    if not isinstance(event, dict):
        print("ERROR: GitHub event JSON root must be an object.", file=sys.stderr)
        return 1

    if event_name == "pull_request":
        pr = event.get("pull_request")
        if not isinstance(pr, dict):
            print("ERROR: Missing pull_request payload in event JSON.", file=sys.stderr)
            return 1
        base_obj = pr.get("base")
        head_obj = pr.get("head")
        if not isinstance(base_obj, dict) or not isinstance(head_obj, dict):
            print("ERROR: Invalid base/head object in pull_request event.", file=sys.stderr)
            return 1
        base_sha = base_obj.get("sha", "")
        head_sha = head_obj.get("sha", "")
        if not base_sha or not head_sha:
            print("ERROR: Missing base/head SHA in pull_request event.", file=sys.stderr)
            return 1
        return check_range(str(base_sha), str(head_sha), cwd)

    if event_name == "push":
        before = str(event.get("before") or "")
        after = str(event.get("after") or os.environ.get("GITHUB_SHA") or "")
        if before and after and not ZERO_SHA_RE.match(before) and not ZERO_SHA_RE.match(after):
            anc = _run_git(["merge-base", "--is-ancestor", before, after], cwd)
            if anc.returncode == 0:
                return check_range(before, after, cwd)
        raw_commits = event.get("commits", [])
        commits: list[str] = []
        seen_commits: set[str] = set()
        if isinstance(raw_commits, list):
            for item in raw_commits:
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    cid = item["id"].strip()
                    if cid and cid not in seen_commits:
                        seen_commits.add(cid)
                        commits.append(cid)
        if after and not ZERO_SHA_RE.match(after) and after not in seen_commits:
            commits.append(after)
        return check_commits(commits, cwd)

    print(f"ERROR: Unsupported GITHUB_EVENT_NAME: {event_name!r}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enforce Validator Independence Rule.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--staged", action="store_true", help="Check staged changes.")
    group.add_argument("--github-event", action="store_true", help="Check commits from GITHUB_EVENT_PATH.")
    group.add_argument("--range", dest="rev_range", help="Check commit range BASE..HEAD.")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Repository root path.")
    args = parser.parse_args(argv)

    cwd = args.repo_root.resolve()
    if args.staged:
        return check_staged(cwd)
    if args.github_event:
        return check_github_event(cwd)
    if ".." not in args.rev_range:
        print(f"ERROR: Invalid --range '{args.rev_range}'; expected BASE..HEAD.", file=sys.stderr)
        return 1
    base_sha, head_sha = args.rev_range.split("..", 1)
    if not base_sha or not head_sha:
        print(f"ERROR: Invalid --range '{args.rev_range}'; expected BASE..HEAD.", file=sys.stderr)
        return 1
    return check_range(base_sha, head_sha, cwd)


if __name__ == "__main__":
    sys.exit(main())
