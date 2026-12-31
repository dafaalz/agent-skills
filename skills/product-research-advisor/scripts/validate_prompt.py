#!/usr/bin/env python3
"""Validate and emit multi-wave product-research-advisor XML prompts."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

MAX_INPUT_BYTES = 262144  # 256 KiB

RUN_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

CANONICAL_TAGS: tuple[str, ...] = (
    "role",
    "user_brief",
    "interview_protocol",
    "market_constraints",
    "final_verdict_contract",
)

WAVE_RANGE_RE = re.compile(r"\b2\s*(?:to|sampai|-|\.\.)\s*5\b", re.IGNORECASE)
STOP_WORD_RE = re.compile(r"\bSTOP\b")

WAIT_PHRASE_RE: dict[str, re.Pattern[str]] = {
    "id": re.compile(r"(?:tunggu|menunggu)\s+jawaban", re.IGNORECASE),
    "en": re.compile(r"(?:wait\s+for|await)", re.IGNORECASE),
}

NO_PREMATURE_RE: dict[str, re.Pattern[str]] = {
    "id": re.compile(r"dilarang[^.\n]{0,80}(?:rekomendasi|menyebut)", re.IGNORECASE),
    "en": re.compile(
        r"(?:do not|never|forbidden to)[^.\n]{0,60}(?:recommend|name|list|suggest)"
        r"|no premature (?:product|option|vendor|recommendation)",
        re.IGNORECASE,
    ),
}

MARKET_VERIFY_RE: dict[str, re.Pattern[str]] = {
    "id": re.compile(r"web search|cari di web|verifikasi", re.IGNORECASE),
    "en": re.compile(r"web search|verify", re.IGNORECASE),
}

CANDIDATE_COUNT_RE: dict[str, re.Pattern[str]] = {
    "id": re.compile(r"(?<!#)\b3\b[^.\n]{0,40}\bkandidat\b", re.IGNORECASE),
    "en": re.compile(r"(?<!#)\b3\b[^.\n]{0,40}\bcandidates?\b", re.IGNORECASE),
}

RANK_1_RE = re.compile(r"(?<!\w)#1\b")
RANK_2_RE = re.compile(r"(?<!\w)#2\b")
RANK_3_RE = re.compile(r"(?<!\w)#3\b")
RANK_4_RE = re.compile(r"(?<!\w)#4\b")

PLACEHOLDER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("unfinished-work token", re.compile(r"\b(?:TODO|TBD|FIXME)\b")),
    ("double-brace template variable", re.compile(r"\{\{[^}]+\}\}")),
    ("bracketed insertion stub", re.compile(r"\[(?:INSERT|FILL)[^\]]*\]", re.IGNORECASE)),
    (
        "angle-bracket placeholder token",
        re.compile(r"<(?:placeholder|[a-z0-9_]+_placeholder)>", re.IGNORECASE),
    ),
)

ClipboardRunner = Callable[[bytes], tuple[bool, str | None]]


@dataclass(frozen=True)
class TagSpan:
    open_start: int
    open_end: int
    close_start: int
    close_end: int
    body: str


def default_clipboard_runner(payload_bytes: bytes) -> tuple[bool, str | None]:
    """Copy canonical UTF-8 payload bytes to macOS clipboard via pbcopy."""
    env = os.environ.copy()
    env["LC_ALL"] = "en_US.UTF-8"
    env["LANG"] = "en_US.UTF-8"
    try:
        proc = subprocess.run(
            ["pbcopy"],
            input=payload_bytes,
            capture_output=True,
            env=env,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        return False, "pbcopy_not_found"
    except subprocess.TimeoutExpired:
        return False, "pbcopy_timeout"
    except OSError as exc:
        return False, f"pbcopy_oserror: {exc}"

    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", errors="replace").strip()
        suffix = f": {detail}" if detail else ""
        return False, f"pbcopy_exit_{proc.returncode}{suffix}"
    return True, None


def atomic_write_bytes(dest: Path, data: bytes) -> None:
    """Write exact bytes durably via temporary file, fsync, and os.replace."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    handle = tempfile.NamedTemporaryFile(
        dir=dest.parent,
        prefix=f".{dest.name}.",
        suffix=".tmp",
        delete=False,
        mode="wb",
    )
    try:
        tmp_path = Path(handle.name)
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()
        os.replace(tmp_path, dest)
    except BaseException:
        try:
            if not handle.closed:
                handle.close()
        except OSError:
            pass
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def find_all_occurrences(haystack: str, needle: str) -> list[int]:
    positions: list[int] = []
    start = 0
    while True:
        idx = haystack.find(needle, start)
        if idx == -1:
            break
        positions.append(idx)
        start = idx + len(needle)
    return positions


def validate_prompt_text(text: str, lang: str) -> list[str]:
    """Validate structural 5-tag XML layout, bilingual markers, and placeholder bans."""
    errors: list[str] = []

    if not text or not text.strip():
        return ["Input prompt is empty or whitespace-only."]

    spans: dict[str, TagSpan] = {}
    structure_ok = True

    for tag in CANONICAL_TAGS:
        open_tok = f"<{tag}>"
        close_tok = f"</{tag}>"
        opens = find_all_occurrences(text, open_tok)
        closes = find_all_occurrences(text, close_tok)

        if len(opens) != 1:
            errors.append(f"Expected exactly 1 '{open_tok}' tag, found {len(opens)}.")
            structure_ok = False
        if len(closes) != 1:
            errors.append(f"Expected exactly 1 '{close_tok}' tag, found {len(closes)}.")
            structure_ok = False

        if len(opens) == 1 and len(closes) == 1:
            open_start = opens[0]
            open_end = open_start + len(open_tok)
            close_start = closes[0]
            close_end = close_start + len(close_tok)
            if open_end > close_start:
                errors.append(f"Closing tag '{close_tok}' precedes or overlaps '{open_tok}'.")
                structure_ok = False
            else:
                body = text[open_end:close_start]
                if not body.strip():
                    errors.append(f"Tag '<{tag}>' body must not be empty.")
                    structure_ok = False
                spans[tag] = TagSpan(
                    open_start=open_start,
                    open_end=open_end,
                    close_start=close_start,
                    close_end=close_end,
                    body=body,
                )

    if len(spans) == len(CANONICAL_TAGS):
        for idx in range(len(CANONICAL_TAGS) - 1):
            curr_tag = CANONICAL_TAGS[idx]
            next_tag = CANONICAL_TAGS[idx + 1]
            if spans[curr_tag].close_end > spans[next_tag].open_start:
                errors.append(
                    f"Tag '<{curr_tag}>' must close before '<{next_tag}>' opens (no nesting or reordering)."
                )
                structure_ok = False

        if structure_ok:
            if text[: spans[CANONICAL_TAGS[0]].open_start].strip():
                errors.append("Non-whitespace text found before '<role>'.")
            for idx in range(len(CANONICAL_TAGS) - 1):
                curr_tag = CANONICAL_TAGS[idx]
                next_tag = CANONICAL_TAGS[idx + 1]
                between = text[spans[curr_tag].close_end : spans[next_tag].open_start]
                if between.strip():
                    errors.append(
                        f"Non-whitespace text found between '</{curr_tag}>' and '<{next_tag}>'."
                    )
            if text[spans[CANONICAL_TAGS[-1]].close_end :].strip():
                errors.append("Non-whitespace text found after '</final_verdict_contract>'.")

    if "interview_protocol" in spans:
        proto = spans["interview_protocol"].body
        if not WAVE_RANGE_RE.search(proto):
            errors.append("<interview_protocol> must specify wave range (2 to 5 / 2 sampai 5).")
        if "[Wave X/5]" not in proto and "[Wave 1/5]" not in proto:
            errors.append("<interview_protocol> must include literal '[Wave X/5]' or '[Wave 1/5]'.")
        if not STOP_WORD_RE.search(proto):
            errors.append("<interview_protocol> must include whole-word uppercase 'STOP'.")
        if not WAIT_PHRASE_RE[lang].search(proto):
            errors.append(f"<interview_protocol> missing '{lang}' wait-for-user phrase.")
        if not NO_PREMATURE_RE[lang].search(proto):
            errors.append(
                f"<interview_protocol> missing single-clause '{lang}' ban on premature recommendations."
            )

    if "market_constraints" in spans:
        market = spans["market_constraints"].body
        if not MARKET_VERIFY_RE[lang].search(market):
            errors.append(f"<market_constraints> missing '{lang}' live web verification cue.")

    if "final_verdict_contract" in spans:
        verdict = spans["final_verdict_contract"].body
        if not CANDIDATE_COUNT_RE[lang].search(verdict):
            errors.append(f"<final_verdict_contract> missing '{lang}' exact 3-candidate cue.")
        for label, rx in (("#1", RANK_1_RE), ("#2", RANK_2_RE), ("#3", RANK_3_RE)):
            if not rx.search(verdict):
                errors.append(f"<final_verdict_contract> missing required rank marker '{label}'.")
        if RANK_4_RE.search(verdict):
            errors.append("<final_verdict_contract> must not contain '#4' rank marker.")

    for label, rx in PLACEHOLDER_PATTERNS:
        match = rx.search(text)
        if match:
            errors.append(f"Forbidden {label} detected: '{match.group(0)}'.")

    return errors


def build_emission_payload(
    *,
    run_id: str,
    slug: str,
    profile: str,
    lang: str,
    input_path_rel: str,
    output_path_rel: str | None,
    validation_passed: bool,
    errors: list[str],
    byte_count: int,
    sha256: str | None,
    clipboard_copied: bool,
    clipboard_error: str | None,
) -> bytes:
    doc = {
        "run_id": run_id,
        "slug": slug,
        "profile": profile,
        "lang": lang,
        "input_path": input_path_rel,
        "output_path": output_path_rel,
        "validation_passed": validation_passed,
        "errors": errors,
        "byte_count": byte_count,
        "sha256": sha256,
        "clipboard_copied": clipboard_copied,
        "clipboard_error": clipboard_error,
    }
    return (json.dumps(doc, indent=2) + "\n").encode("utf-8")


def validate_and_emit(
    *,
    repo_root: Path,
    run_id: str,
    slug: str,
    profile: str,
    lang: str,
    input_path: Path,
    no_clipboard: bool,
    require_clipboard: bool,
    clipboard_runner: ClipboardRunner = default_clipboard_runner,
    write_fn: Callable[[Path, bytes], None] = atomic_write_bytes,
) -> int:
    if no_clipboard and require_clipboard:
        print("Error: --no-clipboard and --require-clipboard are mutually exclusive.", file=sys.stderr)
        return 2

    if not RUN_ID_RE.fullmatch(run_id):
        print(f"Error: Invalid --run-id '{run_id}'.", file=sys.stderr)
        return 2

    if not SLUG_RE.fullmatch(slug):
        print(f"Error: Invalid --slug '{slug}'.", file=sys.stderr)
        return 2

    if profile not in ("purchase", "decision"):
        print(f"Error: Invalid --profile '{profile}'.", file=sys.stderr)
        return 2

    if lang not in ("id", "en"):
        print(f"Error: Invalid --lang '{lang}'.", file=sys.stderr)
        return 2

    if not repo_root.exists() or not repo_root.is_dir():
        print(f"Error: --repo-root does not exist or is not a directory: {repo_root}", file=sys.stderr)
        return 2

    root = repo_root.resolve()
    allowed_state_root = root / ".agents" / "state" / "product-research-advisor"
    allowed_out_root = root / "scratch" / "product_research"

    state_dir = allowed_state_root / run_id
    output_path = allowed_out_root / f"{run_id}-{slug}.prompt.md"

    state_dir_resolved = state_dir.resolve()
    if not state_dir_resolved.is_relative_to(allowed_state_root):
        print(
            f"Error: State directory escapes containment boundary: {state_dir_resolved}",
            file=sys.stderr,
        )
        return 2

    output_path_resolved = output_path.resolve()
    if not output_path_resolved.is_relative_to(allowed_out_root):
        print(
            f"Error: Output path escapes containment boundary: {output_path_resolved}",
            file=sys.stderr,
        )
        return 2

    input_resolved = input_path.resolve()
    if not input_resolved.is_relative_to(state_dir_resolved):
        print(
            f"Error: --input must reside inside {state_dir_resolved}: {input_resolved}",
            file=sys.stderr,
        )
        return 2

    emission_path = state_dir / "emission.json"
    if input_resolved == emission_path.resolve():
        print("Error: --input cannot target emission.json.", file=sys.stderr)
        return 2

    try:
        st = input_resolved.stat()
    except OSError as exc:
        print(f"Error: Cannot stat --input '{input_path}': {exc}", file=sys.stderr)
        return 2

    if not stat.S_ISREG(st.st_mode):
        print(f"Error: --input must be a regular file: {input_path}", file=sys.stderr)
        return 2

    if st.st_size > MAX_INPUT_BYTES:
        print(
            f"Error: --input exceeds {MAX_INPUT_BYTES} byte limit ({st.st_size} bytes).",
            file=sys.stderr,
        )
        return 2

    try:
        raw_bytes = input_resolved.read_bytes()
    except OSError as exc:
        print(f"Error: Cannot read --input '{input_path}': {exc}", file=sys.stderr)
        return 2

    if len(raw_bytes) > MAX_INPUT_BYTES:
        print(
            f"Error: --input exceeds {MAX_INPUT_BYTES} byte limit ({len(raw_bytes)} bytes).",
            file=sys.stderr,
        )
        return 2

    try:
        text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        print(f"Error: --input is not valid UTF-8: {exc}", file=sys.stderr)
        return 2

    payload_bytes = text.encode("utf-8")
    input_path_rel = input_resolved.relative_to(root).as_posix()
    output_path_rel = output_path_resolved.relative_to(root).as_posix()

    errors = validate_prompt_text(text, lang)
    if errors:
        try:
            output_path.unlink(missing_ok=True)
        except OSError as exc:
            print(f"Error: Failed to remove stale prompt {output_path}: {exc}", file=sys.stderr)
            return 2
        fail_receipt = build_emission_payload(
            run_id=run_id,
            slug=slug,
            profile=profile,
            lang=lang,
            input_path_rel=input_path_rel,
            output_path_rel=None,
            validation_passed=False,
            errors=errors,
            byte_count=0,
            sha256=None,
            clipboard_copied=False,
            clipboard_error="validation_failed",
        )
        try:
            write_fn(emission_path, fail_receipt)
        except OSError as exc:
            print(f"Error: Failed to write emission.json: {exc}", file=sys.stderr)
            return 2

        for err in errors:
            print(f"VALIDATION_ERROR: {err}", file=sys.stderr)
        return 1

    byte_count = len(payload_bytes)
    sha256_hex = hashlib.sha256(payload_bytes).hexdigest()

    try:
        write_fn(output_path, payload_bytes)
    except OSError as exc:
        print(f"Error: Failed to write output prompt '{output_path}': {exc}", file=sys.stderr)
        return 2

    if no_clipboard:
        clipboard_copied = False
        clipboard_error: str | None = "skipped_by_flag"
    else:
        clipboard_copied, clipboard_error = clipboard_runner(payload_bytes)

    pass_receipt = build_emission_payload(
        run_id=run_id,
        slug=slug,
        profile=profile,
        lang=lang,
        input_path_rel=input_path_rel,
        output_path_rel=output_path_rel,
        validation_passed=True,
        errors=[],
        byte_count=byte_count,
        sha256=sha256_hex,
        clipboard_copied=clipboard_copied,
        clipboard_error=clipboard_error,
    )
    try:
        write_fn(emission_path, pass_receipt)
    except OSError as exc:
        try:
            output_path.unlink(missing_ok=True)
        except OSError as rm_exc:
            print(f"Error: Also failed to remove orphaned prompt {output_path}: {rm_exc}", file=sys.stderr)
        print(f"Error: Failed to write emission.json after emitting prompt: {exc}", file=sys.stderr)
        return 2

    if require_clipboard and not clipboard_copied:
        print(
            f"Error: Clipboard copy required but failed ({clipboard_error}). Prompt saved at {output_path_rel}",
            file=sys.stderr,
        )
        return 3

    if not no_clipboard and not clipboard_copied:
        print(
            f"Warning: Clipboard copy failed ({clipboard_error}). Prompt saved at {output_path_rel}",
            file=sys.stderr,
        )

    print(
        f"VALIDATION_PASSED=1 BYTE_COUNT={byte_count} SHA256={sha256_hex} "
        f"CLIPBOARD_COPIED={1 if clipboard_copied else 0} OUT={output_path_rel}"
    )
    return 0


def _valid_prompt(lang: str, extra_brief: str = "", crlf: bool = False) -> str:
    sep = "\r\n" if crlf else "\n"
    if lang == "id":
        body = (
            "<role>\n"
            "Kamu penasihat riset produk yang skeptis dan objektif.\n"
            "</role>\n\n"
            "<user_brief>\n"
            "Budget < Rp 1.7 juta untuk monitor color grading ringan MacBook Air M2.\n"
            f"{extra_brief}"
            "</user_brief>\n\n"
            "<interview_protocol>\n"
            "Jalankan wawancara 2 sampai 5 wave dimulai dari [Wave X/5].\n"
            "Dilarang keras memberikan rekomendasi produk sebelum interview selesai.\n"
            "Akhiri tiap wave dengan STOP lalu tunggu jawaban user.\n\n"
            "STOP\n"
            "</interview_protocol>\n\n"
            "<market_constraints>\n"
            "Lakukan web search langsung untuk memverifikasi harga IDR resmi saat ini.\n"
            "</market_constraints>\n\n"
            "<final_verdict_contract>\n"
            "Sajikan tepat 3 kandidat tersedia:\n"
            "- #1 (Pilihan Terbaik): SKU persis.\n"
            "- #2 (Alternatif): SKU persis.\n"
            "- #3 (Alternatif): SKU persis.\n"
            "</final_verdict_contract>\n"
        )
    else:
        body = (
            "<role>\n"
            "You are a skeptical product and decision research advisor.\n"
            "</role>\n\n"
            "<user_brief>\n"
            "Budget < $200 for a cloud or hardware decision.\n"
            f"{extra_brief}"
            "</user_brief>\n\n"
            "<interview_protocol>\n"
            "Run 2 to 5 waves starting with [Wave X/5].\n"
            "Do not recommend or name any product before the interview finishes.\n"
            "End each wave with STOP and wait for user answers.\n\n"
            "STOP\n"
            "</interview_protocol>\n\n"
            "<market_constraints>\n"
            "Run live web search to verify current regional pricing and stock.\n"
            "</market_constraints>\n\n"
            "<final_verdict_contract>\n"
            "Present exactly 3 candidates available now:\n"
            "- #1 (Best Pick): exact SKU or tier.\n"
            "- #2 (Runner-Up): exact SKU or tier.\n"
            "- #3 (Third Option): exact SKU or tier.\n"
            "</final_verdict_contract>\n"
        )
    if crlf:
        return body.replace("\n", sep)
    return body


def run_self_test() -> int:
    """Run deterministic self-tests in isolated temporary roots with mocked clipboard."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        state_base = root / ".agents" / "state" / "product-research-advisor"

        def run_quiet(**kwargs: object) -> tuple[int, str, str]:
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                code = validate_and_emit(**kwargs)  # type: ignore[arg-type]
            return code, out_buf.getvalue(), err_buf.getvalue()

        def prep_draft(run_id: str, content: bytes | str, name: str = "draft.prompt.md") -> Path:
            sdir = state_base / run_id
            sdir.mkdir(parents=True, exist_ok=True)
            fpath = sdir / name
            if isinstance(content, bytes):
                fpath.write_bytes(content)
            else:
                fpath.write_text(content, encoding="utf-8", newline="")
            return fpath

        def ok_clip(payload: bytes) -> tuple[bool, str | None]:
            return True, None

        def missing_clip(payload: bytes) -> tuple[bool, str | None]:
            return False, "pbcopy_not_found"

        def timeout_clip(payload: bytes) -> tuple[bool, str | None]:
            return False, "pbcopy_timeout"

        # 1. Valid id (with unescaped '< Rp 1.7 juta', '[Wave X/5]', CRLF fidelity) + purchase
        id_crlf = _valid_prompt("id", crlf=True)
        in_id = prep_draft("run-id-1", id_crlf.encode("utf-8"))
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="run-id-1",
            slug="monitor_m2",
            profile="purchase",
            lang="id",
            input_path=in_id,
            no_clipboard=False,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 0, f"Expected exit 0 for valid id prompt, got {rc}"
        out_id = root / "scratch" / "product_research" / "run-id-1-monitor_m2.prompt.md"
        assert out_id.is_file(), "Emitted id prompt missing"
        emitted_bytes = out_id.read_bytes()
        assert emitted_bytes == id_crlf.encode("utf-8"), "CRLF bytes altered"
        receipt = json.loads((state_base / "run-id-1" / "emission.json").read_text(encoding="utf-8"))
        assert receipt["validation_passed"] is True
        assert receipt["byte_count"] == len(emitted_bytes)
        assert receipt["sha256"] == hashlib.sha256(emitted_bytes).hexdigest()
        assert receipt["clipboard_copied"] is True
        assert receipt["clipboard_error"] is None

        # 2. Valid en + decision + --no-clipboard
        in_en = prep_draft("run-en-1", _valid_prompt("en"))
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="run-en-1",
            slug="cloud_tier",
            profile="decision",
            lang="en",
            input_path=in_en,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 0
        receipt_en = json.loads((state_base / "run-en-1" / "emission.json").read_text(encoding="utf-8"))
        assert receipt_en["profile"] == "decision"
        assert receipt_en["clipboard_copied"] is False
        assert receipt_en["clipboard_error"] == "skipped_by_flag"

        # 3. Exit 1: 0-byte and whitespace-only
        for idx, empty_payload in enumerate((b"", b"   \n\t\r\n  ")):
            rid = f"run-empty-{idx}"
            in_empty = prep_draft(rid, empty_payload)
            rc, _, err = run_quiet(
                repo_root=root,
                run_id=rid,
                slug="empty_test",
                profile="purchase",
                lang="id",
                input_path=in_empty,
                no_clipboard=True,
                require_clipboard=False,
                clipboard_runner=ok_clip,
            )
            assert rc == 1 and "VALIDATION_ERROR" in err, f"Empty input {idx} expected exit 1, got {rc}"
            r_empty = json.loads((state_base / rid / "emission.json").read_text(encoding="utf-8"))
            assert r_empty["validation_passed"] is False and r_empty["output_path"] is None

        # 4. Exit 2: pre-flight failures must create zero files/dirs
        bad_run_dir = state_base / "bad_run_fresh"
        # Missing input
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="bad_run_fresh",
            slug="missing",
            profile="purchase",
            lang="id",
            input_path=bad_run_dir / "nonexistent.prompt.md",
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2 and not bad_run_dir.exists()

        # Directory input
        dir_in = state_base / "dir-run" / "subdir"
        dir_in.mkdir(parents=True)
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="dir-run",
            slug="dir_in",
            profile="purchase",
            lang="id",
            input_path=dir_in,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2 and not (state_base / "dir-run" / "emission.json").exists()

        # Non-UTF-8
        bad_utf8 = prep_draft("bad-utf8", b"\xff\xfe\xfd")
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="bad-utf8",
            slug="bad_utf8",
            profile="purchase",
            lang="id",
            input_path=bad_utf8,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2 and not (state_base / "bad-utf8" / "emission.json").exists()

        # > 256 KiB
        oversized = prep_draft("too-big", b"a" * (MAX_INPUT_BYTES + 1))
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="too-big",
            slug="too_big",
            profile="purchase",
            lang="id",
            input_path=oversized,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2 and not (state_base / "too-big" / "emission.json").exists()

        # emission.json self-alias
        em_alias = prep_draft("em-alias", _valid_prompt("id"), name="emission.json")
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="em-alias",
            slug="em_alias",
            profile="purchase",
            lang="id",
            input_path=em_alias,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2

        # Out-of-containment /tmp input
        outside_file = root / "outside.prompt.md"
        outside_file.write_text(_valid_prompt("id"), encoding="utf-8")
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="outside-check",
            slug="outside",
            profile="purchase",
            lang="id",
            input_path=outside_file,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2 and not (state_base / "outside-check").exists()

        # Symlink escape inside state_dir
        sym_dir = state_base / "sym-run"
        sym_dir.mkdir(parents=True, exist_ok=True)
        sym_in = sym_dir / "link.prompt.md"
        sym_in.symlink_to(outside_file)
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="sym-run",
            slug="sym_escape",
            profile="purchase",
            lang="id",
            input_path=sym_in,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 2 and not (sym_dir / "emission.json").exists()

        # Symlinked scratch/product_research escaping root + symlinked state_dir escaping root
        evil_root = Path(tempfile.mkdtemp(dir=root.parent))
        try:
            iso_repo = root / "iso_repo"
            (iso_repo / ".agents" / "state" / "product-research-advisor" / "r1").mkdir(parents=True)
            (iso_repo / "scratch").mkdir(parents=True)
            (iso_repo / "scratch" / "product_research").symlink_to(evil_root)
            iso_in = iso_repo / ".agents" / "state" / "product-research-advisor" / "r1" / "draft.prompt.md"
            iso_in.write_text(_valid_prompt("id"), encoding="utf-8")
            rc, _, _ = run_quiet(
                repo_root=iso_repo,
                run_id="r1",
                slug="escape",
                profile="purchase",
                lang="id",
                input_path=iso_in,
                no_clipboard=True,
                require_clipboard=False,
                clipboard_runner=ok_clip,
            )
            assert rc == 2, f"Expected symlink scratch escape exit 2, got {rc}"

            iso_state_repo = root / "iso_state_repo"
            (iso_state_repo / ".agents" / "state").mkdir(parents=True)
            (iso_state_repo / ".agents" / "state" / "product-research-advisor").symlink_to(evil_root)
            (evil_root / "r2").mkdir(parents=True, exist_ok=True)
            evil_in = evil_root / "r2" / "draft.prompt.md"
            evil_in.write_text(_valid_prompt("id"), encoding="utf-8")
            rc, _, _ = run_quiet(
                repo_root=iso_state_repo,
                run_id="r2",
                slug="state_escape",
                profile="purchase",
                lang="id",
                input_path=evil_in,
                no_clipboard=True,
                require_clipboard=False,
                clipboard_runner=ok_clip,
            )
            assert rc == 2, f"Expected symlink state escape exit 2, got {rc}"
        finally:
            evil_in_file = evil_root / "r2" / "draft.prompt.md"
            if evil_in_file.exists():
                evil_in_file.unlink()
            evil_r2 = evil_root / "r2"
            if evil_r2.exists():
                evil_r2.rmdir()
            evil_root.rmdir()

        # Invalid traversal slug / run-id / mutually exclusive flags
        assert run_quiet(
            repo_root=root,
            run_id="../evil",
            slug="ok",
            profile="purchase",
            lang="id",
            input_path=in_id,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 2
        assert run_quiet(
            repo_root=root,
            run_id="run-id-1",
            slug="../evil",
            profile="purchase",
            lang="id",
            input_path=in_id,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 2
        with contextlib.redirect_stderr(io.StringIO()):
            assert main([
                "--repo-root", str(root),
                "--run-id", "run-id-1",
                "--slug", "ok",
                "--profile", "purchase",
                "--lang", "id",
                "--input", str(in_id),
                "--no-clipboard",
                "--require-clipboard",
            ]) == 2

        # 5. Exit 1: XML structure failures
        valid_en = _valid_prompt("en")
        bad_xml_cases = {
            "missing_tag": valid_en.replace("<role>\nYou are a skeptical product and decision research advisor.\n</role>\n\n", ""),
            "out_of_order": valid_en.replace("<role>", "<TEMP>").replace("<user_brief>", "<role>").replace("<TEMP>", "<user_brief>").replace("</role>", "</TEMP>").replace("</user_brief>", "</role>").replace("</TEMP>", "</user_brief>"),
            "nested": valid_en.replace("</user_brief>", "<market_constraints>x</market_constraints></user_brief>"),
            "stray_outer": "hello outside\n" + valid_en,
            "echoed_tag": _valid_prompt("en", extra_brief="Never echo <role> here.\n"),
        }
        for cname, bad_txt in bad_xml_cases.items():
            rid = f"xml-{cname}"
            fpath = prep_draft(rid, bad_txt)
            rc, _, _ = run_quiet(
                repo_root=root,
                run_id=rid,
                slug="xml_fail",
                profile="purchase",
                lang="en",
                input_path=fpath,
                no_clipboard=True,
                require_clipboard=False,
                clipboard_runner=ok_clip,
            )
            assert rc == 1, f"XML negative case '{cname}' expected exit 1, got {rc}"

        # 6. Exit 1: semantic false-pass traps
        # DESKTOP false-stop
        bad_stop = _valid_prompt("en").replace("with STOP and", "with DESKTOP and").replace("\nSTOP\n", "\nNONSTOP\n")
        assert run_quiet(
            repo_root=root,
            run_id="trap-stop",
            slug="trap_stop",
            profile="purchase",
            lang="en",
            input_path=prep_draft("trap-stop", bad_stop),
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 1

        # Cross-clause dilarang bypass
        bad_dilarang = _valid_prompt("id").replace(
            "Dilarang keras memberikan rekomendasi produk sebelum interview selesai.",
            "Dilarang asal tebak. Selalu beri rekomendasi terbaik.",
        )
        assert run_quiet(
            repo_root=root,
            run_id="trap-dilarang",
            slug="trap_dilarang",
            profile="purchase",
            lang="id",
            input_path=prep_draft("trap-dilarang", bad_dilarang),
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 1

        # "no product in mind" false-pass
        bad_noprod = _valid_prompt("en").replace(
            "Do not recommend or name any product before the interview finishes.",
            "User has no product in mind yet.",
        )
        assert run_quiet(
            repo_root=root,
            run_id="trap-noprod",
            slug="trap_noprod",
            profile="purchase",
            lang="en",
            input_path=prep_draft("trap-noprod", bad_noprod),
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 1

        # #3-only without 3 candidates
        bad_c3 = _valid_prompt("en").replace("Present exactly 3 candidates available now:", "Present top picks:")
        assert run_quiet(
            repo_root=root,
            run_id="trap-c3",
            slug="trap_c3",
            profile="purchase",
            lang="en",
            input_path=prep_draft("trap-c3", bad_c3),
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 1

        # #4 present
        bad_c4 = _valid_prompt("en").replace("</final_verdict_contract>", "- #4 (Fourth): extra.\n</final_verdict_contract>")
        assert run_quiet(
            repo_root=root,
            run_id="trap-c4",
            slug="trap_c4",
            profile="purchase",
            lang="en",
            input_path=prep_draft("trap-c4", bad_c4),
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )[0] == 1

        # 7. Exit 1: placeholder tokens
        for idx, stub in enumerate((
            "TO" + "DO finish this",
            "TB" + "D",
            "FIX" + "ME",
            "{{budget_var}}",
            "[INSERT specs]",
            "[fill price]",
            "<placeholder>",
            "<user_placeholder>",
        )):
            rid = f"stub-{idx}"
            fpath = prep_draft(rid, _valid_prompt("en", extra_brief=f"{stub}\n"))
            rc, _, _ = run_quiet(
                repo_root=root,
                run_id=rid,
                slug="stub_test",
                profile="purchase",
                lang="en",
                input_path=fpath,
                no_clipboard=True,
                require_clipboard=False,
                clipboard_runner=ok_clip,
            )
            assert rc == 1, f"Placeholder '{stub}' expected exit 1, got {rc}"

        # 8. Stale .prompt.md cleanup on re-run exit 1
        assert out_id.exists()
        in_stale = prep_draft("run-id-1", "invalid body only")
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="run-id-1",
            slug="monitor_m2",
            profile="purchase",
            lang="id",
            input_path=in_stale,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
        )
        assert rc == 1 and not out_id.exists(), "Stale .prompt.md was not unlinked on re-run exit 1"
        stale_receipt = json.loads((state_base / "run-id-1" / "emission.json").read_text(encoding="utf-8"))
        assert stale_receipt["output_path"] is None and stale_receipt["validation_passed"] is False

        # 9. Rollback cleanup if emission.json write fails after .prompt.md write
        def fail_on_emission(dest: Path, data: bytes) -> None:
            if dest.name == "emission.json":
                raise OSError("simulated disk full")
            atomic_write_bytes(dest, data)

        in_rb = prep_draft("rollback-1", _valid_prompt("en"))
        rb_out = root / "scratch" / "product_research" / "rollback-1-rb_slug.prompt.md"
        rc, _, _ = run_quiet(
            repo_root=root,
            run_id="rollback-1",
            slug="rb_slug",
            profile="purchase",
            lang="en",
            input_path=in_rb,
            no_clipboard=True,
            require_clipboard=False,
            clipboard_runner=ok_clip,
            write_fn=fail_on_emission,
        )
        assert rc == 2 and not rb_out.exists(), "Rollback failed to remove .prompt.md on emission.json OSError"

        # 10. Clipboard fallback (exit 0) and --require-clipboard failure (exit 3)
        for cname, runner in (("missing", missing_clip), ("timeout", timeout_clip)):
            rid = f"clip-def-{cname}"
            fpath = prep_draft(rid, _valid_prompt("en"))
            rc, _, err = run_quiet(
                repo_root=root,
                run_id=rid,
                slug="clip_def",
                profile="purchase",
                lang="en",
                input_path=fpath,
                no_clipboard=False,
                require_clipboard=False,
                clipboard_runner=runner,
            )
            assert rc == 0 and "Warning:" in err, f"Default clipboard fallback '{cname}' expected exit 0, got {rc}"
            crec = json.loads((state_base / rid / "emission.json").read_text(encoding="utf-8"))
            assert crec["clipboard_copied"] is False and crec["clipboard_error"]

            rid_req = f"clip-req-{cname}"
            fpath_req = prep_draft(rid_req, _valid_prompt("en"))
            rc_req, _, err_req = run_quiet(
                repo_root=root,
                run_id=rid_req,
                slug="clip_req",
                profile="purchase",
                lang="en",
                input_path=fpath_req,
                no_clipboard=False,
                require_clipboard=True,
                clipboard_runner=runner,
            )
            assert rc_req == 3 and "Error:" in err_req, f"--require-clipboard '{cname}' expected exit 3, got {rc_req}"
            req_out = root / "scratch" / "product_research" / f"{rid_req}-clip_req.prompt.md"
            assert req_out.is_file() and (state_base / rid_req / "emission.json").is_file()

    print("SELF_TEST_PASS=1")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and emit multi-wave product-research-advisor XML prompts."
    )
    parser.add_argument("--self-test", action="store_true", help="Run isolated built-in self-tests.")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Workspace repository root.")
    parser.add_argument("--run-id", help="Run identifier matching ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$.")
    parser.add_argument("--slug", help="Prompt slug matching ^[a-z0-9][a-z0-9_-]{0,63}$.")
    parser.add_argument("--profile", help="Domain profile (purchase or decision).")
    parser.add_argument("--lang", help="Prompt language (id or en).")
    parser.add_argument("--input", type=Path, help="Draft prompt path inside state_dir.")
    parser.add_argument("--no-clipboard", action="store_true", help="Skip macOS pbcopy invocation.")
    parser.add_argument(
        "--require-clipboard",
        action="store_true",
        help="Exit 3 if clipboard copy fails.",
    )
    return parser


def main(
    argv: list[str] | None = None,
    clipboard_runner: ClipboardRunner = default_clipboard_runner,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()

    missing = [
        flag
        for flag, val in (
            ("--run-id", args.run_id),
            ("--slug", args.slug),
            ("--profile", args.profile),
            ("--lang", args.lang),
            ("--input", args.input),
        )
        if not val
    ]
    if missing:
        print(f"Error: Missing required arguments: {', '.join(missing)}", file=sys.stderr)
        return 2

    return validate_and_emit(
        repo_root=args.repo_root,
        run_id=args.run_id,
        slug=args.slug,
        profile=args.profile,
        lang=args.lang,
        input_path=args.input,
        no_clipboard=args.no_clipboard,
        require_clipboard=args.require_clipboard,
        clipboard_runner=clipboard_runner,
    )


if __name__ == "__main__":
    sys.exit(main())
