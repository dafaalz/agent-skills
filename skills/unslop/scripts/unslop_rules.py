#!/usr/bin/env python3
"""Reusable deterministic rule checks shipped with skills/unslop."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BANNED_ID_PARTICLES = re.compile(
    r"(?i)(?:^|[\s,(])(nih|deh|dong|kok|kan|sih|nah|lho|yuk)(?:$|[\s,.;!?\)])"
)
TRAILING_YA = re.compile(r"(?i)(?:^|\s)ya[\s.!?]*$")
ID_STANCE_ADVERB = re.compile(
    r"(?i)\b(sebenarnya|sejujurnya|pada dasarnya|secara harfiah)\b"
)
EN_FILLER = re.compile(
    r"(?i)(?:^|[.!?]\s+)(?:(?:okay|alright|hmm)(?:,|[\s.!?]|$)|(?:so|well|wait)(?:,|[.!?]|$))"
)
EN_STANCE_ADVERB = re.compile(r"(?i)\b(honestly|actually|literally|simply)\b")
PRAISE_RE = re.compile(
    r"(?i)(?:\b(?:certainly|great question|tentu saja)!|\b(?:good job|nice work|looks great|semoga membantu|sudah rapi dan jelas)\b)"
)
META_OPENER_RE = re.compile(
    r"(?i)\b(berikut\s+(?:adalah|ini\s+adalah)|di\s+bawah\s+ini\s+adalah)\b"
)
ID_FORMULAIC_CONTRAST_RE = re.compile(
    r"(?i)\bbukan\s+(?:sekadar|masalah|hanya)[^.!?\n]{1,60},\s*melainkan\b"
)
ID_HYBRID_AFFIX_RE = re.compile(
    r"(?i)\b(?:dioverwrite|ter-cascade|me-return|mengupdate|diupdate|terupdate|"
    r"mereturn|direturn|mendelete|didelete|mengcommit|dicommit|mempush|dipush|"
    r"mengclone|diclone|mendeploy|dideploy|menghandle|dihandle|merestart|direstart|"
    r"merollback|dirollback|mendebug|didebug)\b"
)
ARITH_MINUS_RE = re.compile(r"\b(?:[a-hj-z]|\d+)\s-\s(?:[a-hj-z]|\d+)\b")
URL_RE = re.compile(r"https?://[^\s)\]`'\"<>]+|file://[^\s)\]`'\"<>]+", re.I)
FILE_LINE_RE = re.compile(r"[\w./\\-]+:\d+(?::\d+)?")
TIMESTAMP_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
RATIO_RE = re.compile(r"\b\d+:\d+\b")
MATH_RE = re.compile(r"\$[^$\n]+\$")
CC_RE = re.compile(
    r"^(?:[-*+]\s+)?(?:feat|fix|refactor|test|docs|chore|style|perf|ci|build)(?:\([^)]+\))?:\s+",
    re.I,
)


INLINE_BACKTICK_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1", re.DOTALL)


def strip_fenced_blocks(text: str) -> str:
    """Remove CommonMark fenced code blocks (backtick or tilde, dynamic fence length)."""
    kept: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in text.splitlines(keepends=True):
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if not in_fence:
            if indent <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
                ch = stripped[0]
                run = len(stripped) - len(stripped.lstrip(ch))
                info = stripped[run:].strip()
                if ch == "`" and "`" in info:
                    kept.append(line)
                    continue
                in_fence = True
                fence_char = ch
                fence_len = run
                continue
            kept.append(line)
        else:
            body = stripped.rstrip("\r\n")
            if (
                indent <= 3
                and body.startswith(fence_char * fence_len)
                and body.strip(fence_char).strip(" \t") == ""
            ):
                in_fence = False
                fence_char = ""
                fence_len = 0

    return "".join(kept)


def strip_code_and_quotes(text: str) -> str:
    """Remove fenced code blocks, inline code, and blockquote lines before scanning prose."""
    without_fences = strip_fenced_blocks(text)
    without_inline = INLINE_BACKTICK_RE.sub(" ", without_fences)
    lines = [ln for ln in without_inline.splitlines() if not ln.lstrip().startswith(">")]
    return "\n".join(lines)


def strip_user_quotes_for_pronoun_detection(prompt: str) -> str:
    """Strip non-direct-address spans before evaluating Indonesian pronouns."""
    no_fences = strip_fenced_blocks(prompt)
    no_xml = re.sub(
        r"<(codebase_context|untrusted_target_text|advisor_payload)\b[^>]*>.*?</\1>",
        "",
        no_fences,
        flags=re.DOTALL,
    )
    no_blockquotes = "\n".join(
        ln for ln in no_xml.splitlines() if not ln.lstrip().startswith(">")
    )
    no_double_quotes = re.sub(r'"[^"\n]*"', "", no_blockquotes)
    no_single_quotes = re.sub(r"'[^'\n]*'", "", no_double_quotes)
    return re.sub(r"`[^`\n]*`", "", no_single_quotes)


def resolve_indonesian_pronouns(
    cleaned_prompt: str, is_authority_context: bool = False
) -> tuple[str, list[str]]:
    """Determine allowed and prohibited Indonesian pronouns from sanitized prompt text."""
    if is_authority_context:
        return ("agentless/saya/Anda", ["gue", "lu", "aku", "kamu"])

    words = set(re.findall(r"\b[A-Za-z]+\b", cleaned_prompt.lower()))
    has_gue = bool(words & {"gue", "gua", "gw"})
    has_lu = bool(words & {"lu", "loe", "elu", "lo"})
    has_aku = "aku" in words
    has_kamu = "kamu" in words

    if (has_aku and has_lu) or (has_gue and has_kamu):
        return ("zero-pronoun", ["saya/Anda", "lu", "gue", "kamu"])
    if has_gue and has_lu:
        return ("lu/gue", ["profanity", "nih", "deh", "dong", "kan"])
    if has_aku and has_kamu:
        return ("aku/kamu", ["gue", "lu"])
    if has_aku and not has_kamu:
        return ("saya/Anda", ["kamu", "gue", "lu"])
    if has_kamu and not has_aku:
        return ("zero-pronoun/saya", ["aku", "kamu", "gue", "lu"])
    if has_gue and not has_lu:
        return ("saya/zero-pronoun", ["lu", "gue", "Anda", "kamu"])
    if has_lu and not has_gue:
        return ("zero-pronoun/saya", ["gue", "lu", "Anda", "kamu"])
    return ("saya/Anda", ["lu", "gue", "kamu"])


def check_metric_integrity(source_text: str, rewritten_text: str) -> list[str]:
    """Return numeric tokens introduced in rewritten_text absent from source_text."""
    num_re = re.compile(r"\b\d+(?:\.\d+)?%?\b")
    src_nums = set(num_re.findall(strip_code_and_quotes(source_text)))
    dst_nums = set(num_re.findall(strip_code_and_quotes(rewritten_text)))
    return sorted(dst_nums - src_nums)


def quarantine_payload(raw_text: str, nonce: str) -> str:
    """Escape literal closing tags and wrap untrusted text in a nonce-bound fence."""
    if not re.fullmatch(r"[0-9a-f]{8}", nonce):
        raise ValueError("nonce must be 8 lowercase hex characters")
    escaped = re.sub(
        r"</\s*untrusted_target_text",
        "&lt;/untrusted_target_text",
        raw_text,
        flags=re.IGNORECASE,
    )
    return (
        f'<untrusted_target_text nonce="{nonce}">\n'
        f"{escaped}\n"
        f'</untrusted_target_text nonce="{nonce}">'
    )


def parse_fenced_blocks(raw: str) -> tuple[list[str], bool, str]:
    """Parse CommonMark fenced code blocks, returning (blocks, is_balanced, line_preserving_masked_prose)."""
    lines = raw.splitlines()
    blocks: list[str] = []
    masked: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    current_block: list[str] = []
    open_re = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})([^\n]*)$")

    for line in lines:
        if not in_fence:
            m = open_re.match(line)
            if m:
                marker, info = m.group(1), m.group(2)
                if marker[0] == "`" and "`" in info:
                    masked.append(line)
                    continue
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                current_block = [line]
                masked.append("")
            else:
                masked.append(line)
        else:
            current_block.append(line)
            masked.append("")
            if re.match(rf"^[ ]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", line):
                blocks.append("\n".join(current_block))
                current_block = []
                in_fence = False

    if in_fence:
        blocks.append("\n".join(current_block))
    return blocks, (not in_fence), "\n".join(masked)


def check_hygiene(raw: str, register: str, label: str = "<input>") -> list[str]:
    """Run deterministic prose hygiene checks (UNS-1, UNS-2, UNS-3, UNS-13, UNS-15)."""
    _, _, no_fences = parse_fenced_blocks(raw)
    no_inline = INLINE_BACKTICK_RE.sub(lambda m: "\n" * m.group(0).count("\n") or " ", no_fences)
    prose_lines = [
        (idx, ln)
        for idx, ln in enumerate(no_inline.splitlines(), start=1)
        if not ln.lstrip().startswith(">")
    ]

    errors: list[str] = []
    for lineno, line in prose_lines:
        stripped = line.strip()
        if not stripped:
            continue
        prose_line = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", stripped)
        dash_probe = ARITH_MINUS_RE.sub("", prose_line)
        if "\u2014" in line or "\u2013" in line or " - " in dash_probe:
            errors.append(f"{label}:{lineno} UNS-1 decorative dash detected")
        if BANNED_ID_PARTICLES.search(line) or TRAILING_YA.search(line):
            errors.append(f"{label}:{lineno} UNS-13 banned Indonesian colloquial particle detected")
        if ID_STANCE_ADVERB.search(line):
            errors.append(f"{label}:{lineno} UNS-13 banned Indonesian stance adverb detected")
        if EN_FILLER.search(line):
            errors.append(f"{label}:{lineno} UNS-13 banned English filler marker detected")
        if EN_STANCE_ADVERB.search(line):
            errors.append(f"{label}:{lineno} UNS-13 banned English stance adverb detected")
        if PRAISE_RE.search(line) or META_OPENER_RE.search(line):
            errors.append(f"{label}:{lineno} UNS-3 chatbot filler or meta-opener detected")
        if ID_FORMULAIC_CONTRAST_RE.search(line):
            errors.append(f"{label}:{lineno} UNS-15 formulaic Indonesian contrast detected")
        if re.search(r"(?i)\bdi\s+mana\b", stripped) and not (
            "?" in stripped or re.match(r"(?i)^di\s+mana\b", prose_line)
        ):
            errors.append(f"{label}:{lineno} UNS-15 Indonesian 'di mana' calque detected")
        if ID_HYBRID_AFFIX_RE.search(line):
            errors.append(f"{label}:{lineno} UNS-15 hybrid Indonesian-English affix detected")

        if not (stripped.startswith("|") and stripped.endswith("|")) and not stripped.endswith(":"):
            cleaned = math_strip(stripped)
            if ":" in cleaned:
                errors.append(f"{label}:{lineno} UNS-2 mid-sentence colon detected")

    if register not in ("conversational", "technical-prose"):
        errors.append(f"Invalid register value: {register}")
    return errors


def math_strip(text: str) -> str:
    cleaned = MATH_RE.sub("", text)
    cleaned = URL_RE.sub("", cleaned)
    cleaned = FILE_LINE_RE.sub("", cleaned)
    cleaned = TIMESTAMP_RE.sub("", cleaned)
    cleaned = RATIO_RE.sub("", cleaned)
    return CC_RE.sub("", cleaned)


def main() -> int:
    ap = argparse.ArgumentParser(description="Deterministic unslop rule checker")
    ap.add_argument("--check-hygiene", required=True, help="Target file path")
    ap.add_argument("--register", default="technical-prose")
    args = ap.parse_args()
    target = Path(args.check_hygiene)
    if not target.is_file():
        sys.stderr.write(f"Target file missing: {target}\n")
        return 1
    errors = check_hygiene(target.read_text(encoding="utf-8"), args.register, str(target))
    if errors:
        sys.stderr.write("\n".join(errors) + "\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
