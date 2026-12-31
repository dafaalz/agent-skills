"""Shared dispatch harness for audit round 9-21 scenario tests."""

import os
import subprocess
import sys
from pathlib import Path

T3_BIN = Path.home() / "Library/Application Support/t3/bin"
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
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True)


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
