#!/usr/bin/env python3
"""Deterministic preflight, test runner, and PR body assembly helper."""

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

MIN_BODY_BYTES = 200  # Minimum non-trivial PR body size across required sections
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SECRET_FILE_RE = re.compile(
    r"(^|/)(\.env(\.[^/]+)?|\.envrc|\.npmrc|\.pypirc|\.netrc|\.pgpass|\.htpasswd|"
    r"[^/]*(?:credential|secret|service[_-]account)[^/]*\.(json|ya?ml|toml|ini|conf|cfg|xml|txt|properties)|"
    r"id_(?:rsa|ed25519|ecdsa|dsa)(?:_sk)?$|[^/]+\.(?:pem|key|p12|pfx|p8|jks|keystore|kdbx|ppk))$",
    re.IGNORECASE,
)
SECRET_EXEMPT_RE = re.compile(
    r"(^|/)[^/]+(\.(?:pub|example|sample|template)|[-_]template\.(?:example|sample|txt|md|ya?ml|toml|ini))$",
    re.IGNORECASE,
)
SECRET_LINE_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,}|(?:AKIA|ASIA|AIDA|AROA)[0-9A-Z]{16}|"
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|xox[baprs]-[0-9A-Za-z-]{10,}|xapp-\d-[0-9A-Za-z-]{10,}|"
    r"sk-(?:proj-|ant-|svcacct-|live-|test-)?[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}|"
    r"(?:sk|rk)_live_[0-9A-Za-z]{16,}|whsec_[0-9A-Za-z]{16,}|glpat-[A-Za-z0-9_-]{20,}|"
    r"npm_[A-Za-z0-9]{30,}|pypi-[A-Za-z0-9_-]{30,}|hf_[A-Za-z0-9]{20,}|sbp_[A-Za-z0-9]{20,}|"
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|"
    r"\b[a-z][a-z0-9+.-]*://[^/\s:@\"']{1,64}:[^/\s@\"']{6,}@|"
    r"(?i:Authorization\s*[:=]\s*(?:Bearer|Basic|Token)\s+[A-Za-z0-9._~+/=-]{16,})|"
    r"(?i:(?:[A-Z0-9_]*_)?(?:api_key|secret_key|password|passwd|access_token|private_key|client_secret|aws_secret_access_key)\s*[:=]\s*['\"]?[^\s\"'#;,()\[\]{}]{12,}['\"]?(?=[\s\"'#;,\]}]|$)))"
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


def git(*args: str, check: bool = True, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    res = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if check and res.returncode != 0:
        die(f"FATAL: git {' '.join(args)} failed: {res.stderr.strip()}")
    return res


def repo_root() -> Path:
    return Path(git("rev-parse", "--show-toplevel").stdout.strip()).resolve()


def state_root(root: Path | None = None) -> Path:
    return (root or repo_root()) / ".agents" / "state" / "pull-request"


def halt_file(root: Path | None = None) -> Path:
    return state_root(root) / "HALT_SECRET"


def run_dir(root: Path | None = None) -> Path:
    rr = root or repo_root()
    base = state_root(rr).resolve()
    raw_dir = os.environ.get("PR_RUN_DIR", "").strip()
    if raw_dir:
        candidate = (Path(raw_dir) if Path(raw_dir).is_absolute() else (rr / raw_dir)).resolve()
        if not candidate.is_relative_to(base):
            die(f"FATAL: PR_RUN_DIR escapes {base}: {candidate}")
        d = candidate
    else:
        rid = os.environ.get("PR_RUN_ID", "default").strip() or "default"
        if not RUN_ID_RE.fullmatch(rid) or ".." in rid:
            die(f"FATAL: Invalid PR_RUN_ID '{rid}'.")
        d = (base / rid).resolve()
    d.mkdir(parents=True, exist_ok=True)
    return d


def atomic_write_text(dest: Path, content: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=dest.parent)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def resolve_base(root: Path) -> tuple[str, str]:
    cand = os.environ.get("STACK_BASE", "").strip()
    remotes = [r for r in git("remote", check=False, cwd=root).stdout.splitlines() if r]
    cur_branch = git("symbolic-ref", "--short", "HEAD", check=False, cwd=root).stdout.strip()
    if not cand:
        up = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}", check=False, cwd=root)
        up_ref = up.stdout.strip()
        if up.returncode == 0 and up_ref and (not cur_branch or not up_ref.endswith(f"/{cur_branch}")):
            cand = up_ref
    if not cand:
        for r in remotes:
            sym = git("symbolic-ref", "--short", f"refs/remotes/{r}/HEAD", check=False, cwd=root)
            if sym.returncode == 0 and sym.stdout.strip():
                cand = sym.stdout.strip()
                break
    if not cand:
        trunks = [
            b.strip()
            for b in git("branch", "-r", check=False, cwd=root).stdout.splitlines()
            if re.match(r"^[^/\s]+/(main|master|trunk|develop)$", b.strip())
        ]
        if len(trunks) == 1:
            cand = trunks[0]
    if not cand or cand.startswith("-"):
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
        not any(git("show-ref", "--verify", "--quiet", ref, check=False, cwd=root).returncode == 0 for ref in refs)
        or git("rev-parse", "--verify", f"{cand}^{{commit}}", check=False, cwd=root).returncode != 0
    ):
        die(f"FATAL: Base ref '{cand}' is not a valid branch commit. Set STACK_BASE=<branch>.")

    target = cand.removeprefix("refs/heads/")
    if git("show-ref", "--verify", "--quiet", f"refs/heads/{target}", check=False, cwd=root).returncode != 0:
        matched = False
        for r in remotes:
            for pfx in (f"refs/remotes/{r}/", f"{r}/"):
                if target.startswith(pfx):
                    short = target[len(pfx):]
                    if git("show-ref", "--verify", "--quiet", f"refs/remotes/{r}/{short}", check=False, cwd=root).returncode == 0:
                        target = short
                        matched = True
                        break
            if matched:
                break
    if git("check-ref-format", "--branch", target, check=False, cwd=root).returncode != 0:
        die(f"FATAL: Invalid target branch format '{target}'.")
    return cand, target


def _stream_scan_commits(cand: str, root: Path) -> list[str]:
    hits: list[str] = []
    cmd = [
        "git", "-c", "core.quotepath=false", "log", "-p",
        "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/",
        f"{cand}..HEAD", "--",
    ]
    proc = subprocess.Popen(
        cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
    )
    assert proc.stdout is not None and proc.stderr is not None
    cur_commit, cur_file, lineno, in_hdr = "", "", 0, False
    for raw in proc.stdout:
        line = raw.rstrip("\r\n")
        if line.startswith("commit "):
            cur_commit = line.split()[1][:12]
        elif line.startswith("diff --git "):
            in_hdr = True
        elif in_hdr and line.startswith("+++ "):
            in_hdr = False
            if not line.startswith("+++ /dev/null"):
                cur_file = line[4:].strip().strip('"').removeprefix("b/")
        elif line.startswith("@@ "):
            m = re.search(r"\+(\d+)", line)
            lineno = (int(m.group(1)) - 1) if m else 0
        elif not in_hdr and line.startswith("+"):
            lineno += 1
            if SECRET_LINE_RE.search(line[1:]):
                hits.append(f"HALT: Credential pattern matched at {cur_commit}:{cur_file}:{lineno}:[REDACTED_SECRET_MATCH]")
        elif not in_hdr and line.startswith(" "):
            lineno += 1
    try:
        rc = proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        die("FATAL: git log -p timed out during secret scan.")
    if rc != 0:
        die(f"FATAL: git log -p failed: {proc.stderr.read().strip()}")
    return hits


def cmd_preflight() -> None:
    root = repo_root()
    hf = halt_file(root)
    if hf.exists():
        die("FATAL: HALT_SECRET marker exists. Remediate commits and remove marker before rerunning.")
    rd = run_dir(root)
    cand, target = resolve_base(root)
    head_sha = git("rev-parse", "HEAD", cwd=root).stdout.strip()
    atomic_write_text(rd / "base-ref.txt", target + "\n")
    atomic_write_text(rd / "candidate-base.txt", cand + "\n")
    atomic_write_text(rd / "head-sha.txt", head_sha + "\n")
    atomic_write_text(rd / "commit-log.txt", git("log", f"{cand}..HEAD", "--oneline", "--", cwd=root).stdout)
    atomic_write_text(rd / "diff-stat.txt", git("diff", "--no-ext-diff", f"{cand}...HEAD", "--stat", "--", cwd=root).stdout)
    changed_all = sorted({
        ln.strip()
        for ln in git("log", "--name-only", "--pretty=format:", f"{cand}..HEAD", "--", cwd=root).stdout.splitlines()
        if ln.strip()
    })
    atomic_write_text(rd / "changed-files.txt", "\n".join(changed_all) + ("\n" if changed_all else ""))

    bad_files = [f for f in changed_all if SECRET_FILE_RE.search(f) and not SECRET_EXEMPT_RE.search(f)]
    hits = [f"HALT: Sensitive file detected in commit history: {f}" for f in bad_files]
    hits.extend(_stream_scan_commits(cand, root))
    atomic_write_text(rd / "secret-scan.txt", "\n".join(hits) + ("\n" if hits else ""))
    if hits:
        hf.parent.mkdir(parents=True, exist_ok=True)
        hf.touch()
        die("\n".join(hits))


def cmd_run_tests() -> None:
    root = repo_root()
    rd = run_dir(root)
    for lockfile, argv in RUNNERS:
        if (root / lockfile).is_file():
            atomic_write_text(rd / "test-command.txt", " ".join(argv) + "\n")
            try:
                res = subprocess.run(
                    argv,
                    cwd=root,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=300,
                )
            except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
                die(f"FATAL: Test runner {' '.join(argv)} failed to execute: {exc}")
            atomic_write_text(rd / "test-output.txt", res.stdout)
            atomic_write_text(rd / "test-status.txt", f"{res.returncode}\n")
            if res.returncode != 0:
                die(f"FATAL: {' '.join(argv)} failed with exit code {res.returncode}.")
            return
    status_out = git("status", "-s", cwd=root).stdout.strip() or "(clean working tree)"
    atomic_write_text(rd / "test-status.txt", "0\n")
    atomic_write_text(rd / "verification-evidence.txt", f"git status -s\n{status_out}\n")


def cmd_finalize() -> None:
    root = repo_root()
    if halt_file(root).exists():
        die("FATAL: HALT_SECRET marker exists. Remediate commits before finalizing.")
    rd = run_dir(root)
    base_file, cand_file, head_file = rd / "base-ref.txt", rd / "candidate-base.txt", rd / "head-sha.txt"
    if not base_file.is_file() or not cand_file.is_file() or not head_file.is_file():
        die("FATAL: Missing preflight state files. Rerun preflight.")
    base = base_file.read_text(encoding="utf-8").strip()
    cand = cand_file.read_text(encoding="utf-8").strip()
    recorded_head = head_file.read_text(encoding="utf-8").strip()
    live_head = git("rev-parse", "HEAD", cwd=root).stdout.strip()
    if recorded_head != live_head:
        die(f"FATAL: HEAD drifted since preflight ({recorded_head[:12]} -> {live_head[:12]}). Rerun preflight.")
    if (
        not base
        or not cand
        or git("check-ref-format", "--branch", base, check=False, cwd=root).returncode != 0
        or git("rev-parse", "--verify", f"{cand}^{{commit}}", check=False, cwd=root).returncode != 0
    ):
        die(f"FATAL: Stale or invalid base branch '{base}'. Rerun preflight.")

    tmp, body = rd / "pr-body.md.tmp", rd / "pr-body.md"
    if not tmp.is_file():
        die(f"FATAL: Missing draft body at {tmp}.")
    text = tmp.read_text(encoding="utf-8")
    if SECRET_LINE_RE.search(text):
        die("FATAL: Potential credential pattern detected inside PR draft body.")
    stack = rd / "stack.json"
    if stack.is_file() and stack.stat().st_size > 0 and "\n## Stack\n" not in text:
        try:
            data = json.loads(stack.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            die(f"FATAL: Invalid JSON in {stack}: {exc}")
        if not isinstance(data, dict):
            die(f"FATAL: {stack} root must be a JSON object.")
        pr_num = data.get("parent_pr")
        if isinstance(pr_num, int) and not isinstance(pr_num, bool) and pr_num > 0:
            text += f"\n\n## Stack\n- #{pr_num} (Base layer)\n- Current PR (This branch)\n"
    if len(text.encode("utf-8")) <= MIN_BODY_BYTES:
        die(f"FATAL: {tmp} is too short (must exceed {MIN_BODY_BYTES} bytes).")
    atomic_write_text(body, text)
    tmp.unlink(missing_ok=True)
    print(
        "Suggested publish command for user:\n"
        f"gh pr create --base {shlex.quote(base)} --title {shlex.quote('type(scope): description')} --body-file {shlex.quote(str(body.resolve()))}"
    )


if __name__ == "__main__":
    cmds = {"preflight": cmd_preflight, "run-tests": cmd_run_tests, "finalize": cmd_finalize}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        die("Usage: pr_helper.py <preflight|run-tests|finalize>")
    cmds[sys.argv[1]]()
