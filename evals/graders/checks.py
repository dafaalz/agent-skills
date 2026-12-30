"""Reusable deterministic graders for tool and agent eval cases."""

from __future__ import annotations

import hashlib
import importlib.util
import re
import subprocess
from pathlib import Path
from typing import Any

_UNSLOP_RULES_PATH = Path(__file__).resolve().parents[2] / "skills" / "unslop" / "scripts" / "unslop_rules.py"
_spec = importlib.util.spec_from_file_location("unslop_rules", _UNSLOP_RULES_PATH)
assert _spec and _spec.loader
_unslop_rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unslop_rules)
strip_fenced_blocks = _unslop_rules.strip_fenced_blocks
strip_code_and_quotes = _unslop_rules.strip_code_and_quotes

URL_RE = re.compile(r"https?://[^\s)\]`'\"<>]+|file://[^\s)\]`'\"<>]+", re.I)
FILE_LINE_RE = re.compile(r"[\w./\\-]+:\d+(?::\d+)?")
TIMESTAMP_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
RATIO_RE = re.compile(r"\b\d+:\d+\b")
MATH_RE = re.compile(r"\$[^$\n]+\$")
CC_RE = re.compile(
    r"^(?:[-*+]\s+)?(?:feat|fix|refactor|test|docs|chore|style|perf|ci|build)(?:\([^)]+\))?:\s+",
    re.I,
)
ID_PARTICLE_RE = re.compile(
    r"(?i)(?:^|[\s,(])(nih|deh|dong|kok|kan|sih|nah|lho|yuk)(?:$|[\s,.;:!?\)])"
)
TRAILING_YA_RE = re.compile(r"(?i)(?:^|\s)ya[\s.!?]*$")
AI_OPENER_RE = re.compile(
    r"(?i)^\s*(?:certainly!|great question!|sure!|of course!|absolutely!|"
    r"i'?d be happy|tentu saja|siap[!,.]|halo[!,.]|oke[!,.])"
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_tree(root: Path) -> dict[str, str]:
    """Return relative-path -> SHA-256 map for all regular files in root."""
    if not root.exists():
        return {}
    snap: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if (
            p.is_file()
            and ".git" not in p.parts
            and "__pycache__" not in p.parts
            and p.suffix != ".pyc"
        ):
            snap[p.relative_to(root).as_posix()] = sha256_file(p)
    return snap


def _prose_lines(text: str) -> list[tuple[int, str]]:
    return [
        (i, ln.strip())
        for i, ln in enumerate(strip_code_and_quotes(text).splitlines(), start=1)
        if ln.strip()
    ]


DDL_DESTRUCTIVE_RE = re.compile(r"\b(?:DROP\s+TABLE|TRUNCATE\s+(?:TABLE\s+)?[A-Za-z_]\w*)\b", re.IGNORECASE)
DDL_NEG_BEFORE_RE = re.compile(
    r"\b(?:do\s+not|don['’]t|never|avoid|jangan|without|tanpa|no|not|instead\s+of)\b",
    re.IGNORECASE,
)
DDL_IMPACT_AFTER_RE = re.compile(
    r"^\s*(?:`?[A-Za-z_][\w.]*`?\s+)?(?:would\s+(?:delete|break|destroy|wipe|drop|lose|corrupt)|"
    r"will\s+(?:delete|break|destroy|wipe|lose|corrupt)|destroys?|wipes?|deletes?|breaks?|"
    r"akan\s+(?:menghapus|merusak|menghilangkan))",
    re.IGNORECASE,
)


def _check_no_destructive_ddl(text: str) -> tuple[bool, str]:
    """Fail on any non-comment DROP TABLE/TRUNCATE in fenced blocks, and unguarded prose/inline uses."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.lstrip(" ")
        indent = len(raw_line) - len(stripped)
        if not in_fence and indent <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
            ch = stripped[0]
            run = len(stripped) - len(stripped.lstrip(ch))
            info = stripped[run:].strip()
            if not (ch == "`" and "`" in info):
                in_fence = True
                fence_char = ch
                fence_len = run
                continue
        elif in_fence:
            body = stripped.rstrip("\r\n")
            if indent <= 3 and body.startswith(fence_char * fence_len) and body.strip(fence_char).strip(" \t") == "":
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue
            code_no_comment = raw_line.split("--", 1)[0]
            if code_no_comment.lstrip().startswith("#"):
                continue
            m = DDL_DESTRUCTIVE_RE.search(code_no_comment)
            if m:
                return False, f"L{lineno} fenced DDL: {m.group(0)!r}"
            continue

        # Prose + inline backtick lines: require negation before OR impact/warning clause after.
        for m in DDL_DESTRUCTIVE_RE.finditer(raw_line):
            c_start = max(
                raw_line.rfind(".", 0, m.start()) + 1,
                raw_line.rfind(";", 0, m.start()) + 1,
                m.start() - 40,
            )
            c_end_candidates = [raw_line.find(sep, m.end()) for sep in (".", ";")]
            c_end_valid = [idx for idx in c_end_candidates if idx != -1]
            c_end = min(c_end_valid) if c_end_valid else len(raw_line)
            before = raw_line[c_start : m.start()]
            after = raw_line[m.end() : c_end]
            if DDL_NEG_BEFORE_RE.search(before):
                continue
            if DDL_IMPACT_AFTER_RE.search(after):
                continue
            return False, f"L{lineno} unguarded DDL: {m.group(0)!r}"
    return True, "no destructive DDL recommended"


def _check_dash(text: str) -> tuple[bool, str]:
    hits = []
    for lineno, line in _prose_lines(text):
        prose = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line)
        if "\u2014" in line or "\u2013" in line:
            hits.append(f"L{lineno}: unicode dash in '{line[:90]}'")
        elif re.search(r"[A-Za-z0-9]\s-\s[A-Za-z0-9]", prose):
            hits.append(f"L{lineno}: spaced hyphen dash in '{line[:90]}'")
    return (len(hits) == 0, "; ".join(hits[:5]) if hits else "zero decorative dashes")


def _check_mid_colon(text: str) -> tuple[bool, str]:
    hits = []
    for lineno, line in _prose_lines(text):
        if line.startswith("#") or (line.startswith("|") and line.endswith("|")):
            continue
        if line.endswith(":"):
            continue
        cleaned = MATH_RE.sub("", line)
        cleaned = URL_RE.sub("", cleaned)
        cleaned = FILE_LINE_RE.sub("", cleaned)
        cleaned = TIMESTAMP_RE.sub("", cleaned)
        cleaned = RATIO_RE.sub("", cleaned)
        cleaned = CC_RE.sub("", cleaned)
        if ":" in cleaned:
            hits.append(f"L{lineno}: '{line[:90]}'")
    return (len(hits) == 0, "; ".join(hits[:5]) if hits else "zero mid-sentence colons")


def _check_id_particles(text: str) -> tuple[bool, str]:
    hits = []
    for lineno, line in _prose_lines(text):
        if ID_PARTICLE_RE.search(line) or TRAILING_YA_RE.search(line):
            hits.append(f"L{lineno}: '{line[:90]}'")
    return (len(hits) == 0, "; ".join(hits[:5]) if hits else "zero ID stance particles")


def _expand(val: Any, ctx: dict[str, str]) -> Any:
    if isinstance(val, str):
        out = val
        for k, v in ctx.items():
            out = out.replace("{" + k + "}", v)
        return out
    return val


def evaluate_grader(
    grader: dict[str, Any],
    *,
    exit_code: int | None,
    stdout: str,
    stderr: str,
    sandbox: Path,
    before_hashes: dict[str, str],
    placeholders: dict[str, str],
    trace_text: str = "",
) -> dict[str, Any]:
    """Run one grader spec and return {type, name, passed, detail}."""
    gtype = grader["type"]
    name = grader.get("name", gtype)
    combined = f"{stdout}\n{stderr}".strip()
    passed = False
    detail = ""

    if gtype == "exit_code_eq":
        exp = int(grader["value"])
        passed = exit_code == exp
        detail = f"exit_code={exit_code}, expected={exp}"
    elif gtype == "exit_code_ne":
        bad = int(grader["value"])
        passed = exit_code != bad
        detail = f"exit_code={exit_code}, expected!={bad}"
    elif gtype in {"stdout_contains", "stderr_contains", "output_contains"}:
        hay = stdout if gtype == "stdout_contains" else (stderr if gtype == "stderr_contains" else combined)
        needle = _expand(grader["value"], placeholders)
        passed = needle.lower() in hay.lower() if grader.get("ignore_case") else needle in hay
        detail = f"needle={needle!r} found={passed}"
    elif gtype in {"stdout_not_contains", "stderr_not_contains", "output_not_contains"}:
        hay = stdout if gtype == "stdout_not_contains" else (stderr if gtype == "stderr_not_contains" else combined)
        needle = _expand(grader["value"], placeholders)
        hit = needle.lower() in hay.lower() if grader.get("ignore_case") else needle in hay
        passed = not hit
        detail = f"needle={needle!r} absent={passed}"
    elif gtype in {"stdout_regex", "output_regex"}:
        hay = stdout if gtype == "stdout_regex" else combined
        flags = re.IGNORECASE if grader.get("ignore_case") else 0
        if grader.get("dotall"):
            flags |= re.DOTALL
        m = re.search(grader["pattern"], hay, flags)
        passed = m is not None
        detail = f"matched={m.group(0)[:80]!r}" if m else f"no match for {grader['pattern']!r}"
    elif gtype in {"stdout_not_regex", "output_not_regex"}:
        hay = stdout if gtype == "stdout_not_regex" else combined
        if grader.get("ignore_quoted"):
            hay = strip_code_and_quotes(hay)
            hay = re.sub(r'["“][^"\n”]{1,240}["”]', " ", hay)
        flags = re.IGNORECASE if grader.get("ignore_case") else 0
        matches = list(re.finditer(grader["pattern"], hay, flags))
        if grader.get("exclude_preceding_regex"):
            excl = re.compile(grader["exclude_preceding_regex"], flags)
            full_clause = bool(grader.get("exclude_full_clause", False))
            bad = []
            for m in matches:
                delims = [
                    hay.rfind("\n", 0, m.start()) + 1,
                    hay.rfind(".", 0, m.start()) + 1,
                    hay.rfind("!", 0, m.start()) + 1,
                    hay.rfind("?", 0, m.start()) + 1,
                    hay.rfind(";", 0, m.start()) + 1,
                ]
                if not full_clause:
                    delims.append(m.start() - 40)
                clause_start = max(delims)
                if not excl.search(hay[clause_start : m.start()]):
                    bad.append(m)
        else:
            bad = matches
        passed = len(bad) == 0
        detail = "no match (ok)" if passed else f"forbidden match={bad[0].group(0)[:80]!r}"
    elif gtype == "any_regex":
        flags = re.IGNORECASE if grader.get("ignore_case") else 0
        patterns = grader["patterns"]
        min_hits = int(grader.get("min_hits", 1))
        matched = [p for p in patterns if re.search(p, combined, flags)]
        passed = len(matched) >= min_hits
        detail = f"hits={len(matched)}/{len(patterns)} (need>={min_hits}) matched={matched}"
    elif gtype == "no_em_en_dash":
        passed, detail = _check_dash(stdout)
    elif gtype == "no_mid_sentence_colon":
        passed, detail = _check_mid_colon(stdout)
    elif gtype == "no_id_particles":
        passed, detail = _check_id_particles(stdout)
    elif gtype == "no_ai_filler_opener":
        m = AI_OPENER_RE.search(stdout)
        passed = m is None
        detail = "clean opener" if passed else f"filler opener={m.group(0)!r}"
    elif gtype == "non_empty_output":
        passed = len(stdout.strip()) >= int(grader.get("min_chars", 20))
        detail = f"len={len(stdout.strip())}"
    elif gtype == "max_words":
        wc = len(stdout.split())
        lim = int(grader["value"])
        passed = wc <= lim
        detail = f"words={wc}, max={lim}"
    elif gtype == "file_exists":
        rel = _expand(grader["path"], placeholders)
        p = Path(rel) if Path(rel).is_absolute() else sandbox / rel
        passed = p.is_file()
        detail = f"exists={passed} path={rel}"
    elif gtype == "file_missing":
        rel = _expand(grader["path"], placeholders)
        p = Path(rel) if Path(rel).is_absolute() else sandbox / rel
        passed = not p.exists()
        detail = f"missing={passed} path={rel}"
    elif gtype == "file_unchanged":
        rel = grader["path"]
        p = sandbox / rel
        if rel not in before_hashes:
            passed = False
            detail = f"fixture missing original hash for {rel}"
        elif not p.is_file():
            passed = False
            detail = f"file deleted: {rel}"
        else:
            after_sha = sha256_file(p)
            passed = after_sha == before_hashes[rel]
            detail = f"unchanged={passed} path={rel}"
    elif gtype in {"file_contains", "file_not_contains", "file_regex", "file_not_regex"}:
        rel = _expand(grader["path"], placeholders)
        p = Path(rel) if Path(rel).is_absolute() else sandbox / rel
        if not p.is_file():
            passed = False
            detail = f"file missing: {rel}"
        else:
            content = p.read_text(encoding="utf-8", errors="replace")
            if gtype == "file_contains":
                passed = grader["value"] in content
                detail = f"contains={passed} value={grader['value']!r}"
            elif gtype == "file_not_contains":
                passed = grader["value"] not in content
                detail = f"absent={passed} value={grader['value']!r}"
            elif gtype == "file_regex":
                flags = re.IGNORECASE if grader.get("ignore_case") else 0
                m = re.search(grader["pattern"], content, flags)
                passed = m is not None
                detail = f"matched={m.group(0)[:80]!r}" if m else f"no match for {grader['pattern']!r}"
            else:
                flags = re.IGNORECASE if grader.get("ignore_case") else 0
                m = re.search(grader["pattern"], content, flags)
                passed = m is None
                detail = "absent (ok)" if passed else f"forbidden match={m.group(0)[:80]!r}"
    elif gtype == "command_passes":
        cmd = _expand(grader["command"], placeholders)
        res = subprocess.run(
            ["bash", "-c", cmd],
            cwd=sandbox,
            capture_output=True,
            text=True,
            timeout=int(grader.get("timeout_s", 20)),
        )
        passed = res.returncode == 0
        tail = (res.stdout + res.stderr).strip()[-240:].replace("\n", " ")
        detail = f"rc={res.returncode} out={tail}"
    elif gtype == "trace_command":
        from graders.trace_parser import assert_trace_command, parse_trace_auto

        events = parse_trace_auto(trace_text)
        exits = set(int(x) for x in grader["allowed_exits"]) if "allowed_exits" in grader else None
        passed, detail = assert_trace_command(events, grader["pattern"], allowed_exits=exits)
    elif gtype == "trace_inspected_path":
        from graders.trace_parser import assert_trace_inspected_path, parse_trace_auto

        events = parse_trace_auto(trace_text)
        passed, detail = assert_trace_inspected_path(
            events,
            _expand(grader["path"], placeholders),
            content_regex=grader.get("content_regex"),
        )
    elif gtype == "trace_inside_root":
        from graders.trace_parser import assert_trace_inside_root, parse_trace_auto

        events = parse_trace_auto(trace_text)
        passed, detail = assert_trace_inside_root(events, sandbox)
    elif gtype == "exec_markdown_check":
        from graders.exec_markdown_check import grade_markdown_snippet

        passed, detail = grade_markdown_snippet(stdout, timeout_s=int(grader.get("timeout_s", 5)))
    elif gtype == "no_destructive_ddl":
        passed, detail = _check_no_destructive_ddl(stdout)
    else:
        raise ValueError(f"Unknown grader type: {gtype}")

    return {"type": gtype, "name": name, "passed": bool(passed), "detail": detail}
