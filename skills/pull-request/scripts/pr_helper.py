#!/usr/bin/env python3
"""Deterministic preflight, test runner, and PR body assembly helper."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

STATE_ROOT = Path(".agents/state/pull-request")
HALT_FILE = STATE_ROOT / "HALT_SECRET"
MIN_BODY_BYTES = 200  # Minimum non-trivial PR body size across required sections
SECRET_FILE_RE = re.compile(
    r"(^|/)(\.env(\.[^/]+)?|\.envrc|credentials([-_.]?[^/]+)?\.json|id_(rsa|ed25519|ecdsa|dsa)$|[^/]+\.(pem|key|p12|pfx))$",
    re.IGNORECASE,
)
SECRET_EXEMPT_RE = re.compile(
    r"(^|/)[^/]+(\.(pub|example|sample|template)|[-_]template\.(example|sample|txt|md|yaml|yml|toml|ini))$",
    re.IGNORECASE,
)
SECRET_LINE_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,}|A[KS]IA[0-9A-Z]{16}|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[0-9A-Za-z]{10,48}|"
    r"sk-(proj-|ant-)?[A-Za-z0-9_-]{32,}|AIza[0-9A-Za-z_-]{35}|[sr]k_live_[0-9A-Za-z]{24}|"
    r"[Bb][Ee][Aa][Rr][Ee][Rr]\s+[A-Za-z0-9_.-]+)"
)
RUNNERS = [
    ("pnpm-lock.yaml", ["pnpm", "test"]),
    ("yarn.lock", ["yarn", "test"]),
    ("bun.lock", ["bun", "test"]),
    ("bun.lockb", ["bun", "test"]),
    ("package-lock.json", ["npm", "test"]),
    ("poetry.lock", ["poetry", "run", "pytest"]),
    ("uv.lock", ["uv", "run", "pytest"]),
    ("Pipfile.lock", ["pipenv", "run", "pytest"]),
    ("composer.lock", ["vendor/bin/phpunit"]),
    ("go.mod", ["go", "test", "./..."]),
    ("Cargo.lock", ["cargo", "test"]),
]


def die(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and res.returncode != 0:
        die(f"FATAL: git {' '.join(args)} failed: {res.stderr.strip()}")
    return res


def run_dir() -> Path:
    d = Path(os.environ.get("PR_RUN_DIR", str(STATE_ROOT / os.environ.get("PR_RUN_ID", "default"))))
    d.mkdir(parents=True, exist_ok=True)
    return d


def resolve_base() -> tuple[str, str]:
    cand = os.environ.get("STACK_BASE", "").strip()
    remotes = [r for r in git("remote", check=False).stdout.splitlines() if r]
    if not cand:
        up = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}", check=False)
        if up.returncode == 0 and up.stdout.strip():
            cand = up.stdout.strip()
    if not cand:
        for r in remotes:
            sym = git("symbolic-ref", "--short", f"refs/remotes/{r}/HEAD", check=False)
            if sym.returncode == 0 and sym.stdout.strip():
                cand = sym.stdout.strip()
                break
    if not cand:
        trunks = [
            b.strip()
            for b in git("branch", "-r", check=False).stdout.splitlines()
            if re.match(r"^[^/\s]+/(main|master|trunk|develop)$", b.strip())
        ]
        if len(trunks) == 1:
            cand = trunks[0]
    if not cand:
        die("FATAL: Base ref could not be inferred. Set STACK_BASE=<branch> to disambiguate.")

    refs = (
        [cand]
        if cand.startswith(("refs/heads/", "refs/remotes/"))
        else [
            f"refs/heads/{cand}",
            f"refs/remotes/{cand}",
            *(f"refs/remotes/{r}/{cand}" for r in remotes),
        ]
    )
    if (
        not any(git("show-ref", "--verify", "--quiet", ref, check=False).returncode == 0 for ref in refs)
        or git("rev-parse", "--verify", f"{cand}^{{commit}}", check=False).returncode != 0
    ):
        die(f"FATAL: Base ref '{cand}' is not a valid branch commit. Set STACK_BASE=<branch>.")

    target = cand.removeprefix("refs/heads/")
    if git("show-ref", "--verify", "--quiet", f"refs/heads/{target}", check=False).returncode != 0:
        matched = False
        for r in remotes:
            for pfx in (f"refs/remotes/{r}/", f"{r}/"):
                if target.startswith(pfx):
                    short = target[len(pfx):]
                    if git("show-ref", "--verify", "--quiet", f"refs/remotes/{r}/{short}", check=False).returncode == 0:
                        target = short
                        matched = True
                        break
            if matched:
                break
    if git("check-ref-format", "--branch", target, check=False).returncode != 0:
        die(f"FATAL: Invalid target branch format '{target}'.")
    return cand, target


def cmd_preflight() -> None:
    if HALT_FILE.exists():
        die("FATAL: HALT_SECRET marker exists. Remediate commits and remove marker before rerunning.")
    rd = run_dir()
    cand, target = resolve_base()
    (rd / "base-ref.txt").write_text(target, encoding="utf-8")
    (rd / "candidate-base.txt").write_text(cand, encoding="utf-8")
    (rd / "commit-log.txt").write_text(git("log", f"{cand}..HEAD", "--oneline").stdout, encoding="utf-8")
    (rd / "diff-stat.txt").write_text(git("diff", f"{cand}...HEAD", "--stat").stdout, encoding="utf-8")
    changed = git("diff", f"{cand}...HEAD", "--name-only").stdout
    (rd / "changed-files.txt").write_text(changed, encoding="utf-8")

    if any(SECRET_FILE_RE.search(f) and not SECRET_EXEMPT_RE.search(f) for f in changed.splitlines()):
        HALT_FILE.parent.mkdir(parents=True, exist_ok=True)
        HALT_FILE.touch()
        die("HALT: Sensitive credential or key file detected in diff.")

    hits, cur_file, lineno, in_hdr = [], "", 0, False
    for raw in git("diff", f"{cand}...HEAD").stdout.splitlines():
        if raw.startswith("diff --git"):
            in_hdr = True
        elif in_hdr and raw.startswith("+++ "):
            in_hdr = False
            if not raw.startswith("+++ /dev/null"):
                cur_file = raw[4:].strip().strip('"').removeprefix("b/")
        elif raw.startswith("@@ "):
            m = re.search(r"\+(\d+)", raw)
            lineno = (int(m.group(1)) - 1) if m else 0
        elif not in_hdr and raw.startswith("+"):
            lineno += 1
            if SECRET_LINE_RE.search(raw[1:]):
                hits.append(f"HALT: Credential pattern matched at {cur_file}:{lineno}:[REDACTED_SECRET_MATCH]")
        elif not in_hdr and raw.startswith(" "):
            lineno += 1

    (rd / "secret-scan.txt").write_text("\n".join(hits) + ("\n" if hits else ""), encoding="utf-8")
    if hits:
        HALT_FILE.parent.mkdir(parents=True, exist_ok=True)
        HALT_FILE.touch()
        die("\n".join(hits))


def cmd_run_tests() -> None:
    rd = run_dir()
    for lockfile, argv in RUNNERS:
        if Path(lockfile).is_file():
            (rd / "test-command.txt").write_text(" ".join(argv) + "\n", encoding="utf-8")
            res = subprocess.run(
                argv,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            (rd / "test-output.txt").write_text(res.stdout, encoding="utf-8")
            (rd / "test-status.txt").write_text(f"{res.returncode}\n", encoding="utf-8")
            if res.returncode != 0:
                die(f"FATAL: {' '.join(argv)} failed with exit code {res.returncode}.")
            return
    (rd / "verification-evidence.txt").write_text(git("status", "-s").stdout, encoding="utf-8")


def cmd_finalize() -> None:
    if HALT_FILE.exists():
        die("FATAL: HALT_SECRET marker exists. Remediate commits before finalizing.")
    rd = run_dir()
    base_file, cand_file = rd / "base-ref.txt", rd / "candidate-base.txt"
    if not base_file.is_file() or not cand_file.is_file():
        die("FATAL: Missing base-ref.txt or candidate-base.txt. Rerun preflight.")
    base = base_file.read_text(encoding="utf-8").strip()
    cand = cand_file.read_text(encoding="utf-8").strip()
    if (
        not base
        or not cand
        or git("check-ref-format", "--branch", base, check=False).returncode != 0
        or git("rev-parse", "--verify", f"{cand}^{{commit}}", check=False).returncode != 0
    ):
        die(f"FATAL: Stale or invalid base branch '{base}'. Rerun preflight.")

    tmp, body = rd / "pr-body.md.tmp", rd / "pr-body.md"
    if not tmp.is_file():
        die(f"FATAL: Missing draft body at {tmp}.")
    text = tmp.read_text(encoding="utf-8")
    stack = rd / "stack.json"
    if stack.is_file() and stack.stat().st_size > 0:
        try:
            data = json.loads(stack.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            die(f"FATAL: Invalid JSON in {stack}: {exc}")
        pr_num = data.get("parent_pr")
        if isinstance(pr_num, int) and not isinstance(pr_num, bool) and pr_num > 0:
            text += f"\n\n## Stack\n- #{pr_num} (Base layer)\n- Current PR (This branch)\n"
    if len(text.encode("utf-8")) <= MIN_BODY_BYTES:
        die(f"FATAL: {tmp} is too short (must exceed {MIN_BODY_BYTES} bytes).")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, body)
    print(f'Suggested publish command for user:\ngh pr create --base "{base}" --title "type(scope): description" --body-file "{body.resolve()}"')


if __name__ == "__main__":
    cmds = {"preflight": cmd_preflight, "run-tests": cmd_run_tests, "finalize": cmd_finalize}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        die("Usage: pr_helper.py <preflight|run-tests|finalize>")
    cmds[sys.argv[1]]()
