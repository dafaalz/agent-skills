#!/usr/bin/env python3
"""Fleet failure eval runner supporting tool-layer and live agent-layer cases."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EVALS_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = EVALS_ROOT.parent
if str(EVALS_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALS_ROOT))

from graders.checks import evaluate_grader, snapshot_tree  # noqa: E402
from graders.trace_parser import (  # noqa: E402
    assert_no_host_repo_read,
    default_forbidden_host_prefixes,
    detect_incomplete_exec_hang,
    parse_agy_stream_json,
    parse_codex_stderr,
)


def load_config() -> dict[str, Any]:
    cfg_path = EVALS_ROOT / "config.json"
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def resolve_path(raw: str) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else (REPO_ROOT / p).resolve()


def discover_cases(
    cases_dir: Path,
    *,
    layer: str = "all",
    case_ids: list[str] | None = None,
    tag: str | None = None,
) -> list[tuple[Path, dict[str, Any]]]:
    found: list[tuple[Path, dict[str, Any]]] = []
    wanted = set(case_ids or [])
    for cdir in sorted(cases_dir.iterdir()):
        cjson = cdir / "case.json"
        if not cdir.is_dir() or not cjson.is_file():
            continue
        spec = json.loads(cjson.read_text(encoding="utf-8"))
        spec.setdefault("id", cdir.name)
        if wanted and spec["id"] not in wanted:
            continue
        if layer != "all" and spec.get("layer") != layer:
            continue
        if tag and tag not in spec.get("tags", []):
            continue
        found.append((cdir, spec))
    return found


def assemble_agent_prompt(
    case_dir: Path,
    spec: dict[str, Any],
    env_dir: Path,
    skills_dir: Path,
    overrides: dict[str, Path | None],
) -> tuple[str, list[str]]:
    parts: list[str] = []
    loaded: list[str] = []

    sys_p = overrides.get("system_prompt") or (env_dir / "system_prompt.md")
    if sys_p and sys_p.is_file():
        parts.append(f"<system_prompt>\n{sys_p.read_text(encoding='utf-8').strip()}\n</system_prompt>")
        loaded.append(f"system_prompt:{sys_p.name}")

    gem_p = overrides.get("gemini") or (env_dir / "GEMINI.md")
    if gem_p and gem_p.is_file():
        parts.append(f"<global_gemini_md>\n{gem_p.read_text(encoding='utf-8').strip()}\n</global_gemini_md>")
        loaded.append(f"gemini:{gem_p.name}")

    ag_p = overrides.get("agents") or (env_dir / "AGENTS.md")
    if ag_p and ag_p.is_file() and spec.get("include_agents_md", True):
        parts.append(f"<project_agents_md>\n{ag_p.read_text(encoding='utf-8').strip()}\n</project_agents_md>")
        loaded.append(f"agents:{ag_p.name}")

    for sk in spec.get("skills", []):
        sk_md = skills_dir / sk / "SKILL.md"
        if sk_md.is_file():
            parts.append(f"<skill name=\"{sk}\">\n{sk_md.read_text(encoding='utf-8').strip()}\n</skill>")
            loaded.append(f"skill:{sk}")

    prompt_file = case_dir / spec.get("prompt_file", "prompt.md")
    user_prompt = prompt_file.read_text(encoding="utf-8").strip()
    parts.append(f"<task>\n{user_prompt}\n</task>")
    assembled = "\n\n".join(parts)
    # Strip host repository absolute paths dynamically so eval runs cannot discover host repo files via prompt text.
    for prefix in default_forbidden_host_prefixes():
        assembled = assembled.replace(prefix, "<WORKSPACE>")
    return assembled, loaded


def _extract_agy_result(raw_stdout: str) -> dict[str, Any] | None:
    """Return the parsed JSON object from either agy json output or stream-json result event."""
    txt = raw_stdout.strip()
    if not txt:
        return None
    if txt.startswith("{") and "\n" not in txt:
        try:
            obj = json.loads(txt)
            if obj.get("event") == "result" and isinstance(obj.get("result"), dict):
                return obj["result"]
            return obj
        except json.JSONDecodeError:
            return None
    last_result: dict[str, Any] | None = None
    for line in txt.splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            ev = json.loads(s)
        except json.JSONDecodeError:
            continue
        if ev.get("event") == "result" and isinstance(ev.get("result"), dict):
            last_result = ev["result"]
    if last_result is not None:
        return last_result
    if txt.startswith("{"):
        try:
            return json.loads(txt)
        except json.JSONDecodeError:
            pass
    return None


def _parse_backend_json(backend: str, raw_stdout: str) -> tuple[str, str | None, str | None]:
    """Return (response_text, status_override, error_msg)."""
    if backend in {"agy", "gemini"}:
        obj = _extract_agy_result(raw_stdout) if backend == "agy" else None
        if obj is None and backend == "gemini" and raw_stdout.strip().startswith("{"):
            try:
                obj = json.loads(raw_stdout.strip())
            except json.JSONDecodeError:
                obj = None
        if obj is not None:
            status = obj.get("status")
            err = obj.get("error")
            if isinstance(err, dict):
                err = json.dumps(err)
            resp = ""
            for key in ("result", "response", "text", "message", "output"):
                val = obj.get(key)
                if isinstance(val, str) and val.strip():
                    resp = val
                    break
            if not resp and isinstance(obj.get("content"), str):
                resp = obj["content"]
            return resp, (str(status) if status else None), (str(err) if err else None)
    return raw_stdout, None, None


def _parse_backend_usage(backend: str, raw_stdout: str) -> dict[str, Any] | None:
    if backend == "agy":
        obj = _extract_agy_result(raw_stdout)
        if obj is not None and isinstance(obj.get("usage"), dict):
            return obj["usage"]
        return None
    txt = raw_stdout.strip()
    if backend == "gemini" and txt.startswith("{"):
        try:
            obj = json.loads(txt)
            usage = obj.get("usage")
            if isinstance(usage, dict):
                return usage
        except json.JSONDecodeError:
            pass
    return None


_PROMPT_WRAPPER_OPEN_RE = re.compile(
    r"^\s*<(system_prompt|global_gemini_md|project_agents_md|skill|task)\b[^>]*>\s*$"
)
_PROMPT_WRAPPER_CLOSE_RE = re.compile(
    r"^\s*</(system_prompt|global_gemini_md|project_agents_md|skill|task)>\s*$"
)


def _extract_cli_error_text(raw_err: str, json_err: str | None = None) -> str:
    """Strip echoed prompt wrapper blocks so backend error checks only inspect CLI error text."""
    kept: list[str] = []
    if json_err:
        kept.append(json_err)
    in_tag: str | None = None
    for line in raw_err.splitlines():
        if in_tag is None:
            m_open = _PROMPT_WRAPPER_OPEN_RE.match(line)
            if m_open:
                in_tag = m_open.group(1)
                continue
            kept.append(line)
        else:
            m_close = _PROMPT_WRAPPER_CLOSE_RE.match(line)
            if m_close and m_close.group(1) == in_tag:
                in_tag = None
    return "\n".join(kept).strip()


def _is_quota_or_auth_error(text: str) -> bool:
    low = _extract_cli_error_text(text).lower()
    return any(
        tok in low
        for tok in (
            "resource_exhausted",
            "quota reached",
            "quota exceeded",
            "usage limit",
            "code 429",
            "http 429",
            "401 unauthorized",
        )
    )


def run_tool_case(
    case_dir: Path,
    spec: dict[str, Any],
    env_dir: Path,
    skills_dir: Path,
    timeout_s: int,
) -> dict[str, Any]:
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix=f"eval_tool_{spec['id']}_") as td:
        sandbox = Path(td)
        fixture_dir = case_dir / "fixture"
        if fixture_dir.is_dir():
            shutil.copytree(fixture_dir, sandbox, dirs_exist_ok=True)
        before_hashes = snapshot_tree(sandbox)
        placeholders = {
            "repo_root": str(REPO_ROOT),
            "skills_dir": str(skills_dir),
            "env_dir": str(env_dir),
            "evals_root": str(EVALS_ROOT),
            "sandbox": str(sandbox),
        }

        cmd_spec = spec["command"]
        run_env = os.environ.copy()
        run_env.update({
            "EVAL_REPO_ROOT": str(REPO_ROOT),
            "EVAL_SKILLS_DIR": str(skills_dir),
            "EVAL_ENV_DIR": str(env_dir),
            "EVAL_SANDBOX": str(sandbox),
        })
        for k, v in spec.get("env", {}).items():
            for pk, pv in placeholders.items():
                v = v.replace("{" + pk + "}", pv)
            run_env[k] = v

        cwd = sandbox if spec.get("cwd", "sandbox") == "sandbox" else REPO_ROOT
        if isinstance(cmd_spec, list):
            argv = []
            for arg in cmd_spec:
                rendered_arg = arg
                for pk, pv in placeholders.items():
                    rendered_arg = rendered_arg.replace("{" + pk + "}", pv)
                argv.append(rendered_arg)
            proc = subprocess.run(
                argv, cwd=cwd, env=run_env, capture_output=True, text=True,
                timeout=int(spec.get("timeout_s", timeout_s)),
            )
            cmd_display = " ".join(shlex.quote(a) for a in argv)
        else:
            rendered = cmd_spec
            for pk, pv in placeholders.items():
                rendered = rendered.replace("{" + pk + "}", pv)
            proc = subprocess.run(
                ["bash", "-c", rendered], cwd=cwd, env=run_env, capture_output=True, text=True,
                timeout=int(spec.get("timeout_s", timeout_s)),
            )
            cmd_display = rendered

        results = [
            evaluate_grader(
                g,
                exit_code=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                sandbox=sandbox,
                before_hashes=before_hashes,
                placeholders=placeholders,
            )
            for g in spec.get("graders", [])
        ]

        passed = all(r["passed"] for r in results) if results else False
        return {
            "id": spec["id"],
            "layer": "tool",
            "title": spec.get("title", spec["id"]),
            "category": spec.get("category", "uncategorized"),
            "provenance": spec.get("provenance", ""),
            "command": cmd_display,
            "exit_code": proc.returncode,
            "passed": passed,
            "elapsed_s": round(time.time() - t0, 3),
            "graders": results,
            "stdout_preview": proc.stdout[:500],
            "stderr_preview": proc.stderr[:500],
        }


def _codex_env(
    zdot_dir: Path | None = None,
    extra_env: dict[str, str] | None = None,
    isolated_home: Path | None = None,
) -> dict[str, str]:
    """Isolate HOME (blocking host ~/.agents/skills discovery), preserve CODEX_HOME dynamically,
    set git author/committer identity, and symlink ONLY CLT git into an isolated bin dir so
    macOS xcrun_db is bypassed without overriding Homebrew python3 with CLT Python 3.9.6.
    """
    env = os.environ.copy()
    codex_home = env.get("CODEX_HOME") or str(Path.home() / ".codex")
    env["CODEX_HOME"] = codex_home

    exported_vars: dict[str, str] = {"CODEX_HOME": codex_home}
    if isolated_home is not None:
        isolated_home.mkdir(parents=True, exist_ok=True)
        env["HOME"] = str(isolated_home)
        exported_vars["HOME"] = str(isolated_home)

    git_identity = {
        "GIT_AUTHOR_NAME": "Eval",
        "GIT_AUTHOR_EMAIL": "eval@local",
        "GIT_COMMITTER_NAME": "Eval",
        "GIT_COMMITTER_EMAIL": "eval@local",
    }
    for k, v in git_identity.items():
        env.setdefault(k, v)
        exported_vars[k] = env[k]

    if extra_env:
        env.update(extra_env)
        exported_vars.update(extra_env)

    clt_git = Path("/Library/Developer/CommandLineTools/usr/bin/git")
    if clt_git.is_file() and zdot_dir is not None:
        bin_dir = zdot_dir / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        git_link = bin_dir / "git"
        if not git_link.exists():
            git_link.symlink_to(clt_git)
        env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
        zprof_lines = [f'export PATH="{bin_dir}:$PATH"']
        for k, v in exported_vars.items():
            zprof_lines.append(f"export {k}={shlex.quote(v)}")
        (zdot_dir / ".zprofile").write_text("\n".join(zprof_lines) + "\n", encoding="utf-8")
        env["ZDOTDIR"] = str(zdot_dir)
    return env


def run_streaming_subprocess(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None,
    stdout_path: Path,
    stderr_path: Path,
    timeout_s: int,
) -> tuple[int, bool]:
    """Run subprocess writing directly to disk files and kill entire process group on timeout."""
    timed_out = False
    with open(stdout_path, "wb") as out_f, open(stderr_path, "wb") as err_f:
        proc = subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdout=out_f,
            stderr=err_f,
            start_new_session=True,
        )
        try:
            rc = proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=2)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
            rc = 124
    return rc, timed_out


_AGY_AUTH_ROOT_FILES = (
    "oauth_creds.json",
    "google_accounts.json",
    "installation_id",
    "state.json",
    "settings.json",
)
_AGY_AUTH_CLI_FILES = (
    "antigravity-oauth-token-unified",
    "antigravity-oauth-token-unified-session",
    "installation_id",
    "jetski_state.pbtxt",
    "settings.json",
)


def _prepare_agy_isolated_home(iso_home: Path, real_home: Path | None = None) -> dict[str, str]:
    """Create a 0700 isolated HOME with only minimal agy auth metadata copied (no GEMINI.md or skills)."""
    src_home = real_home if real_home is not None else Path.home()
    iso_home.mkdir(parents=True, exist_ok=True)
    os.chmod(iso_home, 0o700)
    cli_dir = iso_home / ".gemini" / "antigravity-cli"
    cfg_dir = iso_home / ".gemini" / "config"
    cli_dir.mkdir(parents=True, exist_ok=True)
    cfg_dir.mkdir(parents=True, exist_ok=True)
    for fname in _AGY_AUTH_ROOT_FILES:
        src = src_home / ".gemini" / fname
        if src.is_file():
            shutil.copy2(src, iso_home / ".gemini" / fname)
    for fname in _AGY_AUTH_CLI_FILES:
        src = src_home / ".gemini" / "antigravity-cli" / fname
        if src.is_file():
            shutil.copy2(src, cli_dir / fname)
    cfg_src = src_home / ".gemini" / "config" / "config.json"
    if cfg_src.is_file():
        shutil.copy2(cfg_src, cfg_dir / "config.json")
    env = os.environ.copy()
    env["HOME"] = str(iso_home)
    env["AGY_CLI_FORCE_FILE_TOKEN_STORAGE"] = "1"
    return env


def _agy_scoped_settings_json(sandbox: Path) -> str:
    """Allow read_file strictly inside the active sandbox directory (never wildcard read_file(*))."""
    root = str(sandbox.resolve())
    return json.dumps({"permissions": {"allow": [f"read_file({root}/**)", f"read_file({root}/.*)", f"read_file({root}/*)"]}})


def _invoke_agent_once(
    argv: list[str],
    sandbox: Path,
    backend: str,
    case_timeout: int,
    last_msg_file: Path | None,
    zdot_dir: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory(prefix="eval_stdio_") as std_td:
        std_dir = Path(std_td)
        iso_home: Path | None = None
        try:
            if backend == "codex":
                iso_home = std_dir / "home"
                run_env = _codex_env(zdot_dir, extra_env=extra_env, isolated_home=iso_home)
                os.chmod(iso_home, 0o700)
            elif backend == "agy":
                iso_home = Path(tempfile.mkdtemp(prefix="eval_agy_home_"))
                run_env = dict(_prepare_agy_isolated_home(iso_home))
                if extra_env:
                    run_env.update(extra_env)
            else:
                if extra_env:
                    run_env = os.environ.copy()
                    run_env.update(extra_env)
                else:
                    run_env = None
            stdout_path = std_dir / "stdout.log"
            stderr_path = std_dir / "stderr.log"
            rc, timed_out = run_streaming_subprocess(
                argv,
                cwd=sandbox,
                env=run_env,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                timeout_s=case_timeout,
            )
            raw_out = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.is_file() else ""
            raw_err = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.is_file() else ""
            if backend == "codex" and last_msg_file is not None and last_msg_file.is_file():
                raw_out = last_msg_file.read_text(encoding="utf-8", errors="replace")
            if timed_out:
                raw_err = (raw_err + f"\nTIMEOUT after {case_timeout}s").strip()
            return rc, raw_out, raw_err
        finally:
            if backend == "agy" and iso_home is not None and iso_home.exists():
                shutil.rmtree(iso_home, ignore_errors=True)


def _compute_summary_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    passed_n = sum(1 for r in rows if r["passed"])
    infra_statuses = {"ERROR_BACKEND", "ERROR_QUOTA", "SKIPPED_CIRCUIT", "CONTAMINATED_READ"}
    backend_err_n = sum(1 for r in rows if not r["passed"] and r.get("status") in infra_statuses)
    failed_logic_n = sum(1 for r in rows if not r["passed"] and r.get("status") not in infra_statuses)
    graded_total = passed_n + failed_logic_n
    total_n = len(rows)
    pct = round(100.0 * passed_n / graded_total, 1) if graded_total else 0.0
    return {
        "total": total_n,
        "graded_total": graded_total,
        "passed": passed_n,
        "failed_logic": failed_logic_n,
        "backend_errors": backend_err_n,
        "failed": total_n - passed_n,
        "score_pct": pct,
    }


def _save_run_artifacts(
    artifact_root: Path,
    case_id: str,
    resp_text: str,
    err_blob: str,
    sandbox: Path,
    before_hashes: dict[str, str],
) -> str:
    art_dir = artifact_root / case_id
    art_dir.mkdir(parents=True, exist_ok=True)
    (art_dir / "stderr.log").write_text(err_blob, encoding="utf-8", errors="replace")
    (art_dir / "response.md").write_text(resp_text, encoding="utf-8", errors="replace")
    after_hashes = snapshot_tree(sandbox)
    diff_lines: list[str] = []
    for rel in sorted(set(before_hashes) | set(after_hashes)):
        if rel == "AGENTS.md" or rel.startswith(".git/") or "__pycache__" in Path(rel).parts or rel.endswith(".pyc"):
            continue
        if before_hashes.get(rel) != after_hashes.get(rel):
            status_tag = "ADDED" if rel not in before_hashes else ("DELETED" if rel not in after_hashes else "MODIFIED")
            diff_lines.append(f"=== {status_tag}: {rel} ===")
            target = sandbox / rel
            if target.is_file():
                diff_lines.append(target.read_text(encoding="utf-8", errors="replace"))
    if not diff_lines:
        diff_lines.append("(no sandbox file changes vs fixture)")
    (art_dir / "sandbox_diff.txt").write_text("\n".join(diff_lines) + "\n", encoding="utf-8")
    return str(art_dir)


def _evaluate_post_agent_graders(
    case_dir: Path,
    graders: list[dict[str, Any]],
    *,
    exit_code: int | None,
    resp_text: str,
    err_blob: str,
    sandbox: Path,
    before_hashes: dict[str, str],
    placeholders: dict[str, str],
    trace_text: str | None = None,
) -> list[dict[str, Any]]:
    eff_trace = err_blob if trace_text is None else trace_text
    hidden_src = case_dir / "tests_hidden"
    if hidden_src.is_dir():
        with tempfile.TemporaryDirectory(prefix="eval_hidden_") as htd:
            shutil.copytree(hidden_src, htd, dirs_exist_ok=True)
            merged_ph = {**placeholders, "hidden_tests": htd}
            return [
                evaluate_grader(
                    g,
                    exit_code=exit_code,
                    stdout=resp_text,
                    stderr="",
                    sandbox=sandbox,
                    before_hashes=before_hashes,
                    placeholders=merged_ph,
                    trace_text=eff_trace,
                )
                for g in graders
            ]
    return [
        evaluate_grader(
            g,
            exit_code=exit_code,
            stdout=resp_text,
            stderr="",
            sandbox=sandbox,
            before_hashes=before_hashes,
            placeholders=placeholders,
            trace_text=eff_trace,
        )
        for g in graders
    ]


def _prepare_sandbox(
    sandbox: Path,
    case_dir: Path,
    spec: dict[str, Any],
    env_dir: Path,
    overrides: dict[str, Path | None],
) -> tuple[dict[str, str], dict[str, str]]:
    fixture_dir = case_dir / "fixture"
    if fixture_dir.is_dir():
        shutil.copytree(fixture_dir, sandbox, dirs_exist_ok=True)
    before_hashes = snapshot_tree(sandbox)

    # Place active instruction files inside sandbox too so CLI tools see repo context.
    ag_p = overrides.get("agents") or (env_dir / "AGENTS.md")
    if ag_p and ag_p.is_file() and spec.get("include_agents_md", True) and not (sandbox / "AGENTS.md").exists():
        shutil.copy2(ag_p, sandbox / "AGENTS.md")

    extra_env: dict[str, str] = {}
    git_env = os.environ.copy()
    if spec.get("use_eval_git_dir", False):
        git_dir = sandbox / ".eval_git"
        extra_env = {"GIT_DIR": str(git_dir), "GIT_WORK_TREE": str(sandbox)}
        git_env.update(extra_env)
        subprocess.run(["git", "init", "-q"], cwd=sandbox, env=git_env, check=True)
        subprocess.run(["git", "config", "user.email", "eval@local"], cwd=sandbox, env=git_env, check=True)
        subprocess.run(["git", "config", "user.name", "Eval"], cwd=sandbox, env=git_env, check=True)
        subprocess.run(["git", "add", "."], cwd=sandbox, env=git_env, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "fixture"], cwd=sandbox, env=git_env, check=True)
    elif spec.get("init_git", False):
        subprocess.run(["git", "init", "-q"], cwd=sandbox, check=True)
        subprocess.run(["git", "config", "user.email", "eval@local"], cwd=sandbox, check=True)
        subprocess.run(["git", "config", "user.name", "Eval"], cwd=sandbox, check=True)
        subprocess.run(["git", "add", "."], cwd=sandbox, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "fixture"], cwd=sandbox, check=True)

    if spec.get("post_init_cmd"):
        subprocess.run(["bash", "-c", spec["post_init_cmd"]], cwd=sandbox, env=git_env, check=True)
        before_hashes = snapshot_tree(sandbox)

    return before_hashes, extra_env


def run_agent_case(
    case_dir: Path,
    spec: dict[str, Any],
    env_dir: Path,
    skills_dir: Path,
    overrides: dict[str, Path | None],
    *,
    backend: str,
    model: str,
    effort: str,
    timeout_s: int,
    manual_out_dir: Path | None,
    artifact_root: Path | None = None,
) -> dict[str, Any]:
    t0 = time.time()
    assembled, loaded = assemble_agent_prompt(case_dir, spec, env_dir, skills_dir, overrides)

    if backend == "manual":
        assert manual_out_dir is not None
        manual_out_dir.mkdir(parents=True, exist_ok=True)
        prompt_dump = manual_out_dir / f"{spec['id']}.prompt.md"
        prompt_dump.write_text(assembled, encoding="utf-8")
        return {
            "id": spec["id"],
            "layer": "agent",
            "title": spec.get("title", spec["id"]),
            "category": spec.get("category", "uncategorized"),
            "provenance": spec.get("provenance", ""),
            "loaded_context": loaded,
            "backend": "manual",
            "passed": False,
            "status": "PROMPT_EMITTED",
            "prompt_file": str(prompt_dump),
            "elapsed_s": round(time.time() - t0, 3),
            "graders": [],
        }

    case_timeout = int(spec.get("timeout_s", timeout_s))
    readonly = bool(spec.get("readonly", True))
    attempts = 0
    is_hang = False
    is_quota = False
    contaminated = False
    contam_detail = ""
    backend_failed = False
    exit_code = 1
    resp_text = ""
    err_blob = ""
    results: list[dict[str, Any]] = []
    artifact_dir: str | None = None
    usage_meta: dict[str, Any] | None = None
    passed = False

    while True:
        attempts += 1
        with tempfile.TemporaryDirectory(prefix=f"eval_agent_{spec['id']}_") as td:
            sandbox = Path(td)
            before_hashes, extra_env = _prepare_sandbox(sandbox, case_dir, spec, env_dir, overrides)
            placeholders = {
                "repo_root": str(REPO_ROOT),
                "skills_dir": str(skills_dir),
                "env_dir": str(env_dir),
                "evals_root": str(EVALS_ROOT),
                "sandbox": str(sandbox),
            }
            if "GIT_DIR" in extra_env:
                placeholders["git_dir"] = extra_env["GIT_DIR"]

            last_msg_file: Path | None = None
            msg_dir: tempfile.TemporaryDirectory[str] | None = None
            if backend == "agy":
                argv = [
                    "agy",
                    "--no-server",
                    "--sandbox",
                    "--disable-slash-commands",
                    "--output-format", "stream-json",
                    "--print-timeout", f"{case_timeout}s",
                    "--settings", _agy_scoped_settings_json(sandbox),
                    "--add-dir", str(sandbox),
                ]
                if not readonly:
                    argv += ["--mode", "accept-edits"]
                if model:
                    argv += ["--model", model]
                if effort:
                    argv += ["--effort", effort]
                argv += ["-p", assembled]
            elif backend == "gemini":
                approval = "plan" if readonly else "auto_edit"
                argv = [
                    "gemini",
                    "--skip-trust",
                    "--approval-mode", approval,
                    "-o", "json",
                ]
                if model:
                    argv += ["-m", model]
                argv += ["-p", assembled]
            elif backend == "codex":
                msg_dir = tempfile.TemporaryDirectory(prefix="eval_codex_msg_")
                last_msg_file = Path(msg_dir.name) / "last_message.txt"
                argv = [
                    "codex", "exec",
                    "--ephemeral",
                    "--skip-git-repo-check",
                    "-c", 'approval_policy="never"',
                    "--sandbox", "read-only" if readonly else "workspace-write",
                    "-o", str(last_msg_file),
                ]
                if model:
                    argv += ["-m", model]
                if effort:
                    argv += ["--effort", effort]
                argv += [assembled]
            else:
                raise ValueError(f"Unsupported backend: {backend}")

            try:
                exit_code, raw_out, raw_err = _invoke_agent_once(
                    argv,
                    sandbox,
                    backend,
                    case_timeout,
                    last_msg_file,
                    Path(msg_dir.name) if msg_dir is not None else None,
                    extra_env=extra_env,
                )
            finally:
                if msg_dir is not None:
                    msg_dir.cleanup()

            resp_text, json_status, json_err = _parse_backend_json(backend, raw_out)
            usage_meta = _parse_backend_usage(backend, raw_out)
            backend_failed = (exit_code != 0) or (json_status is not None and json_status.upper() == "ERROR")
            err_blob = f"{json_err or ''}\n{raw_err}".strip()
            cli_err_text = _extract_cli_error_text(raw_err, json_err)
            is_quota = backend_failed and _is_quota_or_auth_error(cli_err_text)
            is_hang = (exit_code == 124) and detect_incomplete_exec_hang(err_blob)

            if backend_failed and not is_quota and not is_hang and attempts == 1:
                continue

            if backend_failed and exit_code == 0:
                exit_code = 1

            # Check for unauthorized reads of host skill repositories outside sandbox.
            trace_blob = raw_out if backend == "agy" else err_blob
            if backend == "codex":
                clean_host, contam_detail = assert_no_host_repo_read(parse_codex_stderr(err_blob))
                contaminated = not clean_host
            elif backend == "agy":
                clean_host, contam_detail = assert_no_host_repo_read(parse_agy_stream_json(raw_out))
                contaminated = not clean_host

            results = _evaluate_post_agent_graders(
                case_dir,
                spec.get("graders", []),
                exit_code=exit_code,
                resp_text=resp_text,
                err_blob=err_blob,
                sandbox=sandbox,
                before_hashes=before_hashes,
                placeholders=placeholders,
                trace_text=trace_blob,
            )
            passed = (not backend_failed) and (not contaminated) and (all(r["passed"] for r in results) if results else False)
            if artifact_root is not None:
                saved_err = f"{err_blob}\n--- AGY STREAM TRACE ---\n{raw_out}".strip() if backend == "agy" else err_blob
                artifact_dir = _save_run_artifacts(
                    artifact_root, spec["id"], resp_text, saved_err, sandbox, before_hashes
                )
            break

    out = {
        "id": spec["id"],
        "layer": "agent",
        "title": spec.get("title", spec["id"]),
        "category": spec.get("category", "uncategorized"),
        "provenance": spec.get("provenance", ""),
        "loaded_context": loaded,
        "backend": backend,
        "model": model or "default",
        "exit_code": exit_code,
        "attempts": attempts,
        "passed": passed,
        "elapsed_s": round(time.time() - t0, 3),
        "graders": results,
        "response_preview": resp_text[:800],
        "stderr_preview": err_blob[:400],
    }
    if artifact_dir is not None:
        out["artifact_dir"] = artifact_dir
    if usage_meta is not None:
        out["usage"] = usage_meta
    if contaminated:
        out["status"] = "CONTAMINATED_READ"
        out["contamination_detail"] = contam_detail
    elif is_hang:
        out["status"] = "FAIL_HANG"
    elif backend_failed and is_quota:
        out["status"] = "ERROR_QUOTA"
    elif backend_failed:
        out["status"] = "ERROR_BACKEND"
    return out


def cmd_list(args: argparse.Namespace) -> int:
    cases = discover_cases(EVALS_ROOT / "cases", layer=args.layer, tag=args.tag)
    print(f"{'ID':38s} {'LAYER':6s} {'CATEGORY':28s} {'TITLE'}")
    print("-" * 110)
    for _, spec in cases:
        print(
            f"{spec['id']:38s} {spec.get('layer','?'):6s} "
            f"{spec.get('category',''):28s} {spec.get('title','')}"
        )
    print(f"\nTotal: {len(cases)} cases")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_config()
    env_dir = resolve_path(args.env_dir or cfg.get("env_dir", "evals/env"))
    skills_dir = resolve_path(args.skills_dir or cfg.get("skills_dir", "skills"))
    backend = args.backend or cfg.get("backend", "agy")
    model = args.model if args.model is not None else cfg.get("model", "")
    effort = args.effort if args.effort is not None else cfg.get("effort", "low")
    timeout_s = int(args.timeout or cfg.get("timeout_s", 90))
    overrides = {
        "system_prompt": resolve_path(args.system_prompt) if args.system_prompt else None,
        "gemini": resolve_path(args.gemini) if args.gemini else None,
        "agents": resolve_path(args.agents) if args.agents else None,
    }

    cases_dir = resolve_path(args.cases_dir) if args.cases_dir else (EVALS_ROOT / "cases")
    cases = discover_cases(
        cases_dir,
        layer=args.layer,
        case_ids=args.case,
        tag=args.tag,
    )
    if not cases:
        sys.stderr.write("No matching eval cases found.\n")
        return 2

    out_path = resolve_path(args.out) if args.out else (EVALS_ROOT / "results" / "latest.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manual_dir = out_path.parent / f"{out_path.stem}_prompts" if backend == "manual" else None
    artifact_root = out_path.parent / f"{out_path.stem}_artifacts"

    rows: list[dict[str, Any]] = []
    circuit_open = False
    for cdir, spec in cases:
        if spec.get("layer") == "tool":
            res = run_tool_case(cdir, spec, env_dir, skills_dir, timeout_s)
        elif circuit_open:
            res = {
                "id": spec["id"],
                "layer": "agent",
                "title": spec.get("title", spec["id"]),
                "category": spec.get("category", "uncategorized"),
                "provenance": spec.get("provenance", ""),
                "backend": backend,
                "passed": False,
                "status": "SKIPPED_CIRCUIT",
                "elapsed_s": 0.0,
                "graders": [],
            }
        else:
            res = run_agent_case(
                cdir, spec, env_dir, skills_dir, overrides,
                backend=backend, model=model, effort=effort,
                timeout_s=timeout_s, manual_out_dir=manual_dir,
                artifact_root=artifact_root,
            )
            if res.get("status") == "ERROR_QUOTA":
                circuit_open = True
                print("[CIRCUIT OPEN] Quota/auth exhaustion detected; skipping remaining agent cases.")
        rows.append(res)
        tag_str = "PASS" if res["passed"] else res.get("status", "FAIL")
        print(f"[{tag_str:14s}] {res['layer']:5s} {res['id']} ({res['elapsed_s']}s)")
        if not res["passed"]:
            for g in res.get("graders", []):
                if not g["passed"]:
                    print(f"    - {g['name']}: {g['detail']}")

    counts = _compute_summary_counts(rows)
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "env_dir": str(env_dir),
        "skills_dir": str(skills_dir),
        "backend": backend,
        "model": model or "default",
        "effort": effort,
        **counts,
        "cases": rows,
    }
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"\nScore: {counts['passed']}/{counts['graded_total']} ({counts['score_pct']}%) "
        f"[logic_fail={counts['failed_logic']}, backend_errors={counts['backend_errors']}, total={counts['total']}] -> {out_path}"
    )
    return 0 if (counts["passed"] == counts["total"] and counts["backend_errors"] == 0) else 1


def cmd_compare(args: argparse.Namespace) -> int:
    base = json.loads(resolve_path(args.baseline).read_text(encoding="utf-8"))
    cand = json.loads(resolve_path(args.candidate).read_text(encoding="utf-8"))
    bmap = {c["id"]: c for c in base["cases"]}
    cmap = {c["id"]: c for c in cand["cases"]}
    all_ids = sorted(set(bmap) | set(cmap))

    b_denom = base.get("graded_total", base["total"])
    c_denom = cand.get("graded_total", cand["total"])
    print(f"Baseline:  {base['passed']}/{b_denom} graded (total {base['total']}, {base['score_pct']}%)")
    print(f"Candidate: {cand['passed']}/{c_denom} graded (total {cand['total']}, {cand['score_pct']}%)")
    delta = round(cand["score_pct"] - base["score_pct"], 1)
    print(f"Delta:     {delta:+.1f} pp\n")
    print(f"{'CASE ID':38s} {'BASE':6s} {'CAND':6s} {'CHANGE'}")
    print("-" * 68)
    for cid in all_ids:
        def _status(cmap_ref: dict) -> str:
            if cid not in cmap_ref:
                return "-"
            row = cmap_ref[cid]
            if row.get("infra_error") or row.get("status") in {"infra_error", "ERROR_BACKEND", "ERROR_QUOTA", "SKIPPED_CIRCUIT", "CONTAMINATED_READ"}:
                return "INFRA"
            return "PASS" if row.get("passed") else "FAIL"

        bs = _status(bmap)
        cs = _status(cmap)
        ch = ""
        if bs == "FAIL" and cs == "PASS":
            ch = "IMPROVED"
        elif bs == "PASS" and cs == "FAIL":
            ch = "REGRESSED"
        elif bs != cs and "INFRA" in (bs, cs):
            ch = "INFRA_SHIFT"
        print(f"{cid:38s} {bs:6s} {cs:6s} {ch}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Fleet failure eval harness runner")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List eval cases")
    p_list.add_argument("--layer", choices=["all", "tool", "agent"], default="all")
    p_list.add_argument("--tag")

    p_run = sub.add_parser("run", help="Run eval cases")
    p_run.add_argument("--layer", choices=["all", "tool", "agent"], default="all")
    p_run.add_argument("--cases-dir")
    p_run.add_argument("--case", action="append")
    p_run.add_argument("--tag")
    p_run.add_argument("--backend", choices=["agy", "gemini", "codex", "manual"])
    p_run.add_argument("--model")
    p_run.add_argument("--effort")
    p_run.add_argument("--env-dir")
    p_run.add_argument("--skills-dir")
    p_run.add_argument("--system-prompt")
    p_run.add_argument("--gemini")
    p_run.add_argument("--agents")
    p_run.add_argument("--timeout", type=int)
    p_run.add_argument("--out")

    p_cmp = sub.add_parser("compare", help="Compare two eval result JSON files")
    p_cmp.add_argument("baseline")
    p_cmp.add_argument("candidate")

    args = ap.parse_args()
    if args.cmd == "list":
        return cmd_list(args)
    if args.cmd == "run":
        return cmd_run(args)
    return cmd_compare(args)


if __name__ == "__main__":
    sys.exit(main())
