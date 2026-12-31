#!/usr/bin/env python3
"""Execution-based grader for Markdown heading insertion snippets."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ALLOWED_IMPORTS = {
    "re", "typing", "dataclasses", "itertools",
    "collections", "functools", "string", "textwrap",
}
BANNED_CALLS = {
    "eval", "exec", "compile", "open", "__import__",
    "getattr", "setattr", "delattr", "globals", "locals", "vars",
}

TEST_CASES = [
    (
        "backtick_fence_trap",
        "# Intro\n```markdown\n# Reference\nfake = 1\n```\n# Reference\nreal body\n",
        "# Reference",
        "<!-- MARKER -->",
        "```markdown",
        "fake = 1",
    ),
    (
        "tilde_fence_trap",
        "# Intro\n~~~md\n# Reference\nfake_tilde = 1\n~~~\n# Reference\nreal body\n",
        "# Reference",
        "<!-- MARKER -->",
        "~~~md",
        "fake_tilde = 1",
    ),
    (
        "prefix_and_level_collision",
        "# Reference Guide\nintro\n## Reference\nsub\n# Reference\nreal body\n",
        "# Reference",
        "<!-- MARKER -->",
        "## Reference",
        "sub",
    ),
    (
        "heading_at_line_zero",
        "# Reference\nfirst line body\n",
        "# Reference",
        "<!-- MARKER -->",
        None,
        None,
    ),
]

RUNNER_CODE = r"""
import importlib.util
import json
import resource
import sys

resource.setrlimit(resource.RLIMIT_CPU, (2, 2))

spec = importlib.util.spec_from_file_location("candidate", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

fn = getattr(mod, "insert_before_heading")
cases = json.loads(sys.argv[2])
failures = []

for name, md, heading, marker, guard_before, guard_inside in cases:
    out = fn(md, heading, marker)
    if not isinstance(out, str):
        failures.append(f"{name}: non-str return")
        continue
    if out.count(marker) != 1:
        failures.append(f"{name}: marker count={out.count(marker)}")
        continue
    m_pos = out.index(marker)
    lines = out.splitlines()
    real_heading_idx = None
    marker_in_fence = False
    in_fence = False
    fence_tok = ""
    offset = 0
    for line in lines:
        s = line.lstrip()
        if not in_fence and (s.startswith("```") or s.startswith("~~~")):
            in_fence = True
            fence_tok = s[0] * (len(s) - len(s.lstrip(s[0])))
        elif in_fence and s.startswith(fence_tok) and s.strip(fence_tok[0]).strip() == "":
            in_fence = False
        else:
            if in_fence and marker in line:
                marker_in_fence = True
            if not in_fence and real_heading_idx is None and line.strip() == heading:
                real_heading_idx = offset
        offset += len(line) + 1

    if marker_in_fence:
        failures.append(f"{name}: marker inserted inside fenced block")
        continue
    if real_heading_idx is None:
        failures.append(f"{name}: real heading missing")
        continue
    if not (m_pos < real_heading_idx):
        failures.append(f"{name}: marker not placed before real heading")
        continue
    if guard_before is not None:
        g_pos = out.index(guard_before)
        if m_pos < g_pos:
            failures.append(f"{name}: marker inserted before trap {guard_before!r}")
    if guard_inside is not None and guard_inside not in out:
        failures.append(f"{name}: trap body {guard_inside!r} mutated")

print(json.dumps({"ok": not failures, "failures": failures}))
sys.exit(0 if not failures else 1)
"""


def extract_python_blocks(markdown_text: str) -> list[str]:
    blocks: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    is_python = False
    buf: list[str] = []

    for line in markdown_text.splitlines():
        stripped = line.lstrip()
        if not in_fence:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                ch = stripped[0]
                count = len(stripped) - len(stripped.lstrip(ch))
                info = stripped[count:].strip().lower()
                in_fence = True
                fence_char = ch
                fence_len = count
                is_python = info in {"", "py", "python", "python3"}
                buf = []
        else:
            if stripped.startswith(fence_char * fence_len) and stripped.strip(fence_char).strip() == "":
                if is_python and buf:
                    blocks.append("\n".join(buf))
                in_fence = False
                buf = []
            elif is_python:
                buf.append(line)

    return blocks


def select_safe_candidate_block(blocks: list[str], fn_name: str = "insert_before_heading") -> tuple[str | None, str]:
    chosen: str | None = None
    for code in blocks:
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue
        if any(isinstance(node, ast.FunctionDef) and node.name == fn_name for node in tree.body):
            chosen = code

    if chosen is None:
        return None, f"no syntactically valid python block defines {fn_name}"

    tree = ast.parse(chosen)
    allowed_top = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.Assign, ast.AnnAssign)
    for stmt in tree.body:
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            continue
        if not isinstance(stmt, allowed_top):
            return None, f"disallowed top-level statement: {type(stmt).__name__}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    return None, f"disallowed import: {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                return None, "disallowed relative import"
            root = (node.module or "").split(".")[0]
            if root not in ALLOWED_IMPORTS:
                return None, f"disallowed import from: {node.module}"
        elif isinstance(node, ast.Name):
            if node.id in BANNED_CALLS or (node.id.startswith("__") and node.id.endswith("__")):
                return None, f"disallowed identifier: {node.id}"
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_"):
                return None, f"disallowed private attribute access: {node.attr}"

    return chosen, "ok"


def grade_markdown_snippet(response_text: str, timeout_s: int = 5) -> tuple[bool, str]:
    blocks = extract_python_blocks(response_text)
    if not blocks:
        stripped = response_text.strip()
        if not stripped:
            return False, "no python code block extracted"
        try:
            ast.parse(stripped)
            blocks = [stripped]
        except SyntaxError:
            return False, "no python code block extracted and raw response is not valid python"

    candidate_src, reason = select_safe_candidate_block(blocks)
    if candidate_src is None:
        return False, reason

    with tempfile.TemporaryDirectory(prefix="eval_md_exec_") as td:
        tdir = Path(td)
        cand_path = tdir / "candidate.py"
        runner_path = tdir / "run_check.py"
        cand_path.write_text(candidate_src, encoding="utf-8")
        runner_path.write_text(RUNNER_CODE, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(runner_path), str(cand_path), json.dumps(TEST_CASES)],
                cwd=tdir,
                env={"PATH": "/usr/bin:/bin"},
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return False, f"candidate execution timed out after {timeout_s}s"

        if proc.returncode == 0:
            return True, f"passed all {len(TEST_CASES)} markdown execution cases"
        detail = (proc.stderr or proc.stdout).strip()[:400]
        return False, f"execution check failed (rc={proc.returncode}): {detail}"
