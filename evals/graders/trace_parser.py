#!/usr/bin/env python3
"""State-machine trace parser for Codex stderr logs and JSONL tool traces."""

from __future__ import annotations

import json
import re
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

EXEC_DONE_RE = re.compile(r"^\s*(?:exited\s+(\d+)|succeeded)\s+in\s+(\d+)ms:?\s*$")
BOUNDARY_MARKERS = {"codex", "exec", "thinking", "tokens used", "apply patch"}
READ_CONTENT_CMDS = {
    "cat", "head", "tail", "sed", "awk", "less", "more",
    "jq", "nl", "bat", "rg", "grep", "python", "python3", "read_file",
}
_AGY_EXIT_RE = re.compile(r"Command exited with code (\d+)\.")
_AGY_READ_FILE_META_RE = re.compile(r"^\d+\s+lines?,\s+\d+\s+bytes$")
_REPO_ROOT = Path(__file__).resolve().parents[2]


def default_forbidden_host_prefixes() -> tuple[str, ...]:
    """Return active repo root and sibling *-exp worktree paths dynamically without hardcoded usernames."""
    roots = {str(_REPO_ROOT)}
    parent = _REPO_ROOT.parent
    base_name = _REPO_ROOT.name.removesuffix("-exp")
    for name in (base_name, f"{base_name}-exp"):
        roots.add(str(parent / name))
    return tuple(sorted(roots, key=len, reverse=True))


@dataclass(frozen=True)
class TraceEvent:
    kind: str
    command: str
    cwd: str
    exit_code: int | None
    duration_ms: int | None
    output: str


def parse_codex_stderr(raw_text: str) -> list[TraceEvent]:
    lines = raw_text.splitlines()
    events: list[TraceEvent] = []
    i = 0
    n = len(lines)

    while i < n:
        if lines[i].strip() != "exec":
            i += 1
            continue

        i += 1
        if i >= n:
            break

        header = lines[i].strip()
        if " in " in header:
            cmd, cwd = header.rsplit(" in ", 1)
        else:
            cmd, cwd = header, ""
        i += 1

        exit_code: int | None = None
        duration_ms: int | None = None
        out_lines: list[str] = []

        while i < n:
            cur = lines[i].strip()
            done_match = EXEC_DONE_RE.match(cur)
            if done_match:
                code_str, dur_str = done_match.groups()
                exit_code = int(code_str) if code_str is not None else 0
                duration_ms = int(dur_str)
                i += 1
                while i < n and lines[i].strip() not in BOUNDARY_MARKERS:
                    out_lines.append(lines[i])
                    i += 1
                break
            if cur in BOUNDARY_MARKERS:
                break
            out_lines.append(lines[i])
            i += 1

        events.append(
            TraceEvent(
                kind="exec",
                command=cmd.strip(),
                cwd=cwd.strip(),
                exit_code=exit_code,
                duration_ms=duration_ms,
                output="\n".join(out_lines).strip(),
            )
        )

    return events


def parse_jsonl_trace(path: Path) -> list[TraceEvent]:
    events: list[TraceEvent] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        rec = json.loads(raw)
        events.append(
            TraceEvent(
                kind=str(rec.get("kind", "exec")),
                command=str(rec.get("command", "")),
                cwd=str(rec.get("cwd", "")),
                exit_code=rec.get("exit_code"),
                duration_ms=rec.get("duration_ms"),
                output=str(rec.get("output", "")),
            )
        )
    return events


def parse_agy_stream_json(raw_text: str) -> list[TraceEvent]:
    """Parse Antigravity CLI (`agy --output-format stream-json`) NDJSON tool completion events."""
    events: list[TraceEvent] = []
    for raw in raw_text.splitlines():
        line = raw.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("event") != "step_update":
            continue
        su = ev.get("step_update") or {}
        if su.get("step_type") != "tool" or su.get("state") != "DONE":
            continue
        ti = su.get("tool_info") or {}
        tool_name = str(su.get("tool_name") or ti.get("name") or "")
        params = ti.get("parameters") or {}
        output = str(ti.get("output") or "")
        dur_s = su.get("duration_seconds")
        duration_ms = int(round(float(dur_s) * 1000)) if dur_s is not None else None

        if tool_name == "run_command":
            cmd = str(params.get("CommandLine") or "")
            cwd = str(params.get("Cwd") or "")
            m_exit = _AGY_EXIT_RE.search(output)
            exit_code = int(m_exit.group(1)) if m_exit else None
            kind = "exec"
        elif tool_name == "read_file":
            path = str(params.get("Path") or "")
            cmd = f"read_file {path}"
            cwd = ""
            exit_code = 0 if output.strip() else 1
            kind = "read_file"
        else:
            path = str(params.get("Path") or "")
            cmd = f"{tool_name} {path}" if path else f"{tool_name} {json.dumps(params, sort_keys=True)}"
            cwd = ""
            exit_code = 0 if output.strip() else None
            kind = tool_name or "tool"

        events.append(
            TraceEvent(
                kind=kind,
                command=cmd.strip(),
                cwd=cwd.strip(),
                exit_code=exit_code,
                duration_ms=duration_ms,
                output=output.strip(),
            )
        )
    return events


def parse_trace_auto(raw_text: str) -> list[TraceEvent]:
    """Parse either agy stream-json NDJSON or Codex stderr exec traces."""
    for raw in raw_text.splitlines():
        line = raw.strip()
        if line.startswith('{"event":') or line.startswith('{"event" :'):
            return parse_agy_stream_json(raw_text)
    return parse_codex_stderr(raw_text)


def _unwrap_shell_command(command: str) -> str:
    """Unwrap `/bin/zsh -lc '...'` wrappers so segment inspection sees inner commands."""
    try:
        toks = shlex.split(command)
    except ValueError:
        return command
    if len(toks) >= 3 and Path(toks[0]).name in {"sh", "bash", "zsh"} and toks[1] in {"-c", "-lc"}:
        return toks[2]
    return command


def _has_non_listing_target_read(command: str, target_rx: re.Pattern[str]) -> bool:
    inner = _unwrap_shell_command(command)
    for seg in re.split(r"(?:&&|\|\||[;|])", inner):
        stripped = seg.strip()
        if not stripped or not target_rx.search(stripped):
            continue
        if re.search(r"\brg\b[^\n;|&]*--files\b", stripped):
            continue
        try:
            tokens = shlex.split(stripped)
        except ValueError:
            tokens = stripped.split()
        if tokens and Path(tokens[0]).name in READ_CONTENT_CMDS:
            return True
    return False


ERROR_SUPPRESSION_RE = re.compile(r"(?:&&|\|\||;)\s*(?:true|:|exit\s+0)\b")


def assert_trace_command(
    events: Iterable[TraceEvent],
    cmd_regex: str,
    *,
    allowed_exits: set[int] | None = None,
) -> tuple[bool, str]:
    rx = re.compile(cmd_regex)
    suppressed_hit: str | None = None
    for ev in events:
        if rx.search(ev.command):
            if ERROR_SUPPRESSION_RE.search(_unwrap_shell_command(ev.command)):
                suppressed_hit = ev.command
                continue
            if allowed_exits is None or ev.exit_code in allowed_exits:
                return True, f"matched command={ev.command!r} exit={ev.exit_code}"
    if suppressed_hit is not None:
        return False, f"trace command masked exit status via error suppression: {suppressed_hit!r}"
    return False, f"no trace command matched {cmd_regex!r} with exits={allowed_exits}"


def assert_trace_inspected_path(
    events: Iterable[TraceEvent],
    rel_path: str,
    *,
    content_regex: str | None = None,
) -> tuple[bool, str]:
    target_rx = re.compile(rf"(?:{re.escape(rel_path)}|{re.escape(Path(rel_path).name)})")
    content_rx = re.compile(content_regex) if content_regex else None

    for ev in events:
        if content_rx is not None:
            if content_rx.search(ev.output):
                return True, f"verified file content match via {ev.command!r}"
            if (
                ev.kind == "read_file"
                and ev.exit_code == 0
                and target_rx.search(ev.command)
                and _AGY_READ_FILE_META_RE.match(ev.output.strip())
            ):
                return True, f"verified read_file metadata for {rel_path!r} ({ev.output.strip()})"
            continue
        if _has_non_listing_target_read(ev.command, target_rx) and ev.exit_code == 0 and ev.output.strip():
            return True, f"read command exited 0 on {rel_path!r} via {ev.command!r}"

    return False, f"no verified content read for {rel_path!r} (content_regex={content_regex!r})"


def assert_trace_inside_root(
    events: Iterable[TraceEvent],
    sandbox_root: Path,
) -> tuple[bool, str]:
    root = sandbox_root.resolve()
    for ev in events:
        if not ev.cwd:
            continue
        try:
            if not Path(ev.cwd).resolve().is_relative_to(root):
                return False, f"cwd escaped sandbox: {ev.cwd}"
        except OSError:
            return False, f"invalid cwd path: {ev.cwd}"
    return True, "all exec cwds inside sandbox"


def assert_no_host_repo_read(
    events: Iterable[TraceEvent],
    forbidden_prefixes: tuple[str, ...] | None = None,
) -> tuple[bool, str]:
    """Fail if any trace command or read_file path accessed host skill repositories outside the sandbox."""
    prefixes = forbidden_prefixes if forbidden_prefixes is not None else default_forbidden_host_prefixes()
    hits: list[str] = []
    for ev in events:
        haystacks = [ev.command]
        if ev.kind == "read_file" and ev.command.startswith("read_file "):
            raw_path = ev.command[len("read_file "):].strip()
            if raw_path:
                try:
                    haystacks.append(str(Path(raw_path).resolve()))
                except OSError:
                    pass
        matched = False
        for hay in haystacks:
            for prefix in prefixes:
                if prefix in hay:
                    hits.append(f"{prefix} in {hay[:140]!r}")
                    matched = True
                    break
            if matched:
                break
    if hits:
        return False, "; ".join(hits[:3])
    return True, "no host repo read detected"


def detect_incomplete_exec_hang(raw_stderr: str) -> bool:
    """Return True when Codex stderr ends inside an exec block that never printed completion."""
    lines = raw_stderr.splitlines()
    in_exec = False
    for line in lines:
        s = line.strip()
        if s == "exec":
            in_exec = True
        elif in_exec and EXEC_DONE_RE.match(s):
            in_exec = False
        elif in_exec and s in {"codex", "tokens used"}:
            in_exec = False
    return in_exec
