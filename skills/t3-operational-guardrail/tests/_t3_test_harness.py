"""Shared hermetic dispatch harness for T3 guardrail test suites."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
_DEFAULT_TMP: tempfile.TemporaryDirectory[str] | None = None


def build_isolated_t3_root(root: Path, scripts_dir: Path = REPO_SCRIPTS) -> Path:
    bin_dir = root / "bin"
    ledgers_dir = root / "ledgers"
    sessions_dir = root / "sessions"
    default_sess = sessions_dir / "default"
    for d in (bin_dir, ledgers_dir, default_sess, root / "tokens", root / "worktrees", root / "state"):
        d.mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}
    for src in sorted(scripts_dir.glob("*.py")):
        dst = bin_dir / src.name
        shutil.copy2(src, dst)
        hashes[src.name] = hashlib.sha256(dst.read_bytes()).hexdigest()
    (ledgers_dir / "trusted_root_hashes.json").write_text(
        json.dumps({"bin_hashes": hashes}, indent=2) + "\n",
        encoding="utf-8",
    )
    default_manifest = {
        "session_id": "default",
        "mode": "implement",
        "targets": ["app/Models/User.php"],
        "allowed_tools": [
            "run_command", "edit_file", "create_file", "view_file",
            "read_url_content", "search_web",
        ],
        "commit_allowed": False,
    }
    (default_sess / "task-manifest.json").write_text(
        json.dumps(default_manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return root


def ensure_t3_env() -> tuple[Path, dict[str, str]]:
    global _DEFAULT_TMP
    env_root = os.environ.get("T3_ROOT", "").strip()
    if env_root:
        root = Path(env_root).resolve()
        if not (root / "ledgers" / "trusted_root_hashes.json").is_file():
            build_isolated_t3_root(root)
    else:
        if _DEFAULT_TMP is None:
            _DEFAULT_TMP = tempfile.TemporaryDirectory(prefix="t3_guardrail_test_")
            build_isolated_t3_root(Path(_DEFAULT_TMP.name))
        root = Path(_DEFAULT_TMP.name).resolve()
    env = os.environ.copy()
    env["T3_ROOT"] = str(root)
    env["T3_ROUTER_STATE_FILE"] = str(root / "state" / "t3_router_state.json")
    env.setdefault("GIT_CONFIG_GLOBAL", "/dev/null")
    return root, env


T3_ROOT, _BASE_ENV = ensure_t3_env()
T3_BIN = T3_ROOT / "bin"
DISPATCH = T3_BIN / "t3_dispatch.py"


def dispatch_tool(
    tool: str,
    payload: str,
    session: str,
    cwd: str | None = None,
    targets: list[str] | str | None = None,
    *,
    omit_empty_targets: bool = False,
) -> subprocess.CompletedProcess[str]:
    _, env = ensure_t3_env()
    if cwd is None:
        cwd = os.getcwd()
    args = [
        sys.executable,
        str(DISPATCH),
        "--tool",
        tool,
        "--payload",
        payload,
        "--session",
        session,
    ]
    if targets is not None and not (omit_empty_targets and not targets):
        target_str = targets if isinstance(targets, str) else ",".join(targets)
        args.extend(["--targets", target_str])
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)


def dispatch_cmd(
    cmd_str: str,
    session: str,
    cwd: str | None = None,
    targets: list[str] | str | None = None,
    *,
    omit_empty_targets: bool = False,
) -> subprocess.CompletedProcess[str]:
    return dispatch_tool(
        "run_command",
        cmd_str,
        session=session,
        cwd=cwd,
        targets=targets,
        omit_empty_targets=omit_empty_targets,
    )
