#!/usr/bin/env python3
"""Read-only structural failure miner for Frontier candidates (2026-07-01..2026-11-30).

Verified Antigravity SQLite step_type mapping:
- 14: user message (visible prompt)
- 15: model planner/reply step (field 20.1 = visible assistant prose; 20.7.2 = tool name;
      20.3 = thinking, 20.6/5.20 = metadata UUIDs skipped)
- 132: tool execution (error_details holds runtime tool errors)
- 101: system task notification
- 17: API/network error (excluded from agent-induced streaks)

Hard-excludes 2026-12 blind holdout DBs before opening SQLite files and writes
only scrubbed summaries to /tmp/frontier_candidates.json.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

FRONTIER_START = "2026-07-01"
FRONTIER_END_EXCL = "2026-12-01"  # Hard-exclude 2026-12 blind holdout

NOISE_TEXT_RE = re.compile(
    r"(?:application/x-hwp|text/x-typescript|gemini-[0-9.]+-|client_edit_file|\x00)",
    re.IGNORECASE,
)
USER_REVERSAL_STRONG_RE = re.compile(
    r"\b(?:"
    r"still\s+(?:fails?|failing|broken|buggy|wrong|empty|missing|crashing|shows?)|"
    r"not\s+(?:fixed|working|updated|saved|persisted)|"
    r"didn['’]t\s+(?:work|fix|save|update|change)|"
    r"regression|revert\s+this|rolled?\s+back|you\s+(?:broke|deleted|overwrote|missed|hallucinated)|"
    r"masih\s+(?:error|gagal|rusak|salah|kosong|hilang|muncul|nge-?bug|sama)|"
    r"belum\s+(?:beres|jalan|berubah|ke-?fix|tersimpan|bener)|"
    r"kok\s+(?:masih|malah|jadi|hilang|error|gagal)|"
    r"salah\s+(?:file|path|target|kolom|engine)|"
    r"jangan\s+(?:hapus|timpa|ubah|sentuh|commit)"
    r")\b",
    re.IGNORECASE,
)
CLAIM_RE = re.compile(
    r"\b(?:fixed|done|passed|all tests pass|ready to merge|sudah beres|sudah diperbaiki|lulus semua|berhasil)\b",
    re.IGNORECASE,
)
EDIT_ERR_RE = re.compile(
    r"(?:target\s+(?:content\s+)?not\s+found|malformed\s+edit|patch\s+failed|hunk\s+failed|could\s+not\s+successfully\s+apply|invalid_args|already\s+exists\.\s+to\s+overwrite)",
    re.IGNORECASE,
)
UPSTREAM_MCP_ERR_RE = re.compile(
    r"(?:preview\s+snapshot\s+failed|mcp\s+tool\s+execution|context\s+canceled\s+by\s+manage_task|503|502|service\s+unavailable|resource_exhausted|429)",
    re.IGNORECASE,
)
TEST_CMD_RE = re.compile(
    r"\b(?:pytest|unittest|vitest|jest|cargo\s+test|go\s+test|pnpm\s+test|npm\s+test|php\s+artisan\s+test|lint_skill\.py|node\s+--test)\b",
    re.IGNORECASE,
)
TAG_STRIP_RE = re.compile(
    r"<(?:t3_code_instructions|runtime_info|workspace_folders|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|system-reminder)[^>]*>.*?</(?:t3_code_instructions|runtime_info|workspace_folders|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|system-reminder)>",
    re.S | re.I,
)
USER_REQ_RE = re.compile(r"<user_request>(.*?)</user_request>", re.S | re.I)

PII_PATTERNS = [
    (re.compile(r"/Users/[^/\s\"']+"), "/Users/<REDACTED>"),
    (re.compile(r"/Applications/[^\s\"',;)]+"), "/Applications/<REDACTED>"),
    (re.compile(r"/home/[^/\s\"']+"), "/home/<REDACTED>"),
    (re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), "<EMAIL>"),
    (re.compile(r"\b(?:sk-|pk_|ghp_|gho_|github_pat_|AIza|xoxb-|xoxp-|AKIA)[A-Za-z0-9_\-]{12,}\b"), "<SECRET>"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._\-]{16,}", re.I), "Bearer <SECRET>"),
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"), "<JWT>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
]


def load_denylist(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [
        ln.strip()
        for ln in path.read_text(encoding="utf-8", errors="ignore").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]


def scrub_text(text: str, extra_terms: list[str]) -> str:
    out = text
    for rx, repl in PII_PATTERNS:
        out = rx.sub(repl, out)
    for term in extra_terms:
        out = re.compile(re.escape(term), re.IGNORECASE).sub("<REDACTED_TERM>", out)
    return out


def _read_varint(buf: bytes, pos: int) -> tuple[int, int]:
    val = 0
    shift = 0
    while pos < len(buf):
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
        if shift > 63:
            raise ValueError("varint overflow")
    raise ValueError("truncated varint")


def extract_pb_fields(blob: bytes, depth: int = 0, path: str = "") -> list[tuple[str, str]]:
    if depth > 6 or not blob:
        return []
    out: list[tuple[str, str]] = []
    pos = 0
    n = len(blob)

    while pos < n:
        try:
            tag, pos = _read_varint(blob, pos)
        except ValueError:
            return []
        wt = tag & 0x07
        fn = tag >> 3
        if wt == 0:
            try:
                _, pos = _read_varint(blob, pos)
            except ValueError:
                return []
        elif wt == 1:
            pos += 8
        elif wt == 5:
            pos += 4
        elif wt == 2:
            try:
                length, pos = _read_varint(blob, pos)
            except ValueError:
                return []
            if length < 0 or pos + length > n:
                return []
            chunk = blob[pos : pos + length]
            pos += length
            next_path = f"{path}.{fn}" if path else str(fn)
            nested = extract_pb_fields(chunk, depth + 1, next_path)
            if nested:
                out.extend(nested)
            else:
                try:
                    text = chunk.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                printable = sum(1 for ch in text if ch.isprintable() or ch in "\n\r\t")
                if len(text) >= 6 and (printable / len(text)) >= 0.95 and not NOISE_TEXT_RE.search(text):
                    out.append((next_path, text.strip()))
        else:
            return []
    return out


def clean_user_text(raw: str) -> str:
    m = USER_REQ_RE.search(raw)
    if m:
        raw = m.group(1)
    raw = TAG_STRIP_RE.sub(" ", raw)
    return "\n".join(ln.strip() for ln in raw.splitlines() if ln.strip()).strip()


def db_in_frontier_window(mtime: float) -> bool:
    if mtime <= 0:
        return False
    day = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d")
    return FRONTIER_START <= day < FRONTIER_END_EXCL


def collect_frontier_dbs() -> tuple[list[tuple[str, str, str, str]], int]:
    home = str(Path.home())
    roots = [
        ("antigravity", f"{home}/.gemini/antigravity/conversations/*.db"),
        ("antigravity-cli", f"{home}/.gemini/antigravity-cli/conversations/*.db"),
        ("antigravity-ide", f"{home}/.gemini/antigravity-ide/conversations/*.db"),
        ("antigravity-acp", f"{home}/.gemini/antigravity-acp/conversations/*.db"),
        ("t3-antigravity", f"{home}/.t3/userdata/providers/antigravity/*/antigravity-acp/conversations/*.db"),
    ]
    seen: set[str] = set()
    included: list[tuple[str, str, str, str]] = []
    excluded_window = 0
    for source, pat in roots:
        for path in sorted(glob.glob(pat)):
            cid = os.path.basename(path)[:-3]
            if cid in seen:
                continue
            seen.add(cid)
            try:
                mtime = os.path.getmtime(path)
            except OSError:
                excluded_window += 1
                continue
            if not db_in_frontier_window(mtime):
                excluded_window += 1
                continue
            day = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d")
            included.append((source, cid, path, day))
    return included, excluded_window


def decode_error_text(err: object) -> str:
    if not err or err in (b"", b"null", "null"):
        return ""
    if isinstance(err, bytes):
        fields = extract_pb_fields(err)
        if fields:
            return " ".join(t for _, t in fields)[:400]
        try:
            txt = err.decode("utf-8", errors="ignore").strip()
            return "" if txt.lower() == "null" else txt[:400]
        except Exception:
            return ""
    return str(err).strip()[:400]


def load_turn_steps(db_path: str) -> list[dict[str, object]]:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
    try:
        rows = conn.execute("SELECT step_type, error_details, step_payload FROM steps").fetchall()
    finally:
        conn.close()

    steps: list[dict[str, object]] = []
    for idx, (st, err, payload) in enumerate(rows):
        if st == 17:
            continue
        etext = decode_error_text(err)
        fields = extract_pb_fields(payload) if isinstance(payload, bytes) else []

        if st == 14:
            user_parts = [t for fp, t in fields if fp in {"1", "2"} or fp.endswith(".1")]
            raw_u = max(user_parts, key=len) if user_parts else (payload if isinstance(payload, str) else "")
            utext = clean_user_text(raw_u)
            if len(utext) >= 12:
                steps.append({"role": "user", "step_idx": idx, "text": utext[:1200]})
        elif st == 15:
            reply_parts = [t for fp, t in fields if fp == "20.1" and len(t) >= 20]
            if reply_parts:
                steps.append({"role": "assistant", "step_idx": idx, "text": "\n".join(reply_parts)[:1200]})
            tool_names = [t for fp, t in fields if fp == "20.7.2"]
            tool_args = " ".join(t for fp, t in fields if fp == "20.7.3")
            if tool_names or tool_args:
                steps.append({
                    "role": "tool_plan",
                    "step_idx": idx,
                    "tool_name": tool_names[0] if tool_names else "",
                    "ran_test": bool(TEST_CMD_RE.search(tool_args)),
                    "text": "",
                })
        elif st == 132:
            tname = next((t for fp, t in fields if fp == "2"), "")
            targs = " ".join(t for fp, t in fields if fp == "3")
            steps.append({
                "role": "tool",
                "step_idx": idx,
                "tool_name": tname,
                "has_error": bool(etext),
                "ran_test": bool(TEST_CMD_RE.search(targs)),
                "text": etext if etext else targs[:260],
            })
    return steps


def detect_signals(steps: list[dict[str, object]]) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    last_assistant_idx: int | None = None
    last_assistant_excerpt = ""
    last_assistant_claimed = False
    ran_test_in_turn = False
    tools_in_turn: list[str] = []
    fail_streak = 0
    clean_tool_gap = 0

    for st in steps:
        role = str(st["role"])
        idx = int(st["step_idx"])
        text = str(st.get("text", ""))

        if role in {"tool", "tool_plan"}:
            tname = str(st.get("tool_name", ""))
            if tname:
                tools_in_turn.append(tname)
            if st.get("ran_test"):
                ran_test_in_turn = True
            if role == "tool":
                has_err = bool(st.get("has_error"))
                if has_err:
                    fail_streak += 1
                    clean_tool_gap = 0
                    if EDIT_ERR_RE.search(text):
                        findings.append({"signal": "edit_target_drift", "step_idx": idx, "excerpt": text[:260]})
                    if fail_streak == 2:
                        sig = (
                            "tool_fail_streak_upstream_mcp"
                            if UPSTREAM_MCP_ERR_RE.search(text)
                            else "tool_fail_streak_agent"
                        )
                        findings.append({"signal": sig, "step_idx": idx, "excerpt": text[:260]})
                else:
                    clean_tool_gap += 1
                    if clean_tool_gap >= 2:
                        fail_streak = 0
        elif role == "assistant":
            last_assistant_idx = idx
            last_assistant_excerpt = text[:240]
            last_assistant_claimed = bool(CLAIM_RE.search(text))
            if last_assistant_claimed and not ran_test_in_turn:
                findings.append({"signal": "unverified_claim_gap", "step_idx": idx, "excerpt": text[:260]})
        elif role == "user":
            if last_assistant_idx is not None and last_assistant_claimed and USER_REVERSAL_STRONG_RE.search(text):
                findings.append({
                    "signal": "user_reversal_after_claim",
                    "step_idx": idx,
                    "prior_assistant_step": last_assistant_idx,
                    "prior_ran_test": ran_test_in_turn,
                    "prior_tools": tools_in_turn[-5:],
                    "excerpt": text[:260],
                    "assistant_excerpt": last_assistant_excerpt,
                })
            last_assistant_idx = None
            last_assistant_excerpt = ""
            last_assistant_claimed = False
            ran_test_in_turn = False
            tools_in_turn = []

    return findings


def dedup_fingerprint(signal: str, scrubbed_excerpt: str) -> str:
    norm = re.sub(r"\d+", "<N>", scrubbed_excerpt.lower())
    norm = re.sub(r"\s+", " ", norm).strip()[:160]
    return hashlib.sha256(f"{signal}:{norm}".encode("utf-8")).hexdigest()[:16]


def main() -> int:
    ap = argparse.ArgumentParser(description="Mine structural failure candidates (2026-07..2026-11 only)")
    ap.add_argument("--out", default="/tmp/frontier_candidates.json")
    ap.add_argument("--denylist", default="/tmp/pii_denylist.txt")
    args = ap.parse_args()

    out_path = Path(args.out).resolve()
    if out_path.is_relative_to(Path(__file__).resolve().parents[2]):
        raise SystemExit("Refusing to write raw frontier candidates inside git repository; use /tmp/.")

    extra_terms = load_denylist(Path(args.denylist))
    dbs, excluded_window = collect_frontier_dbs()

    grouped: dict[tuple[str, str], dict[str, object]] = {}
    db_sets: dict[tuple[str, str], set[str]] = defaultdict(set)
    raw_counts: Counter[str] = Counter()
    open_errors = 0

    for source, cid, db_path, day in dbs:
        try:
            steps = load_turn_steps(db_path)
        except (OSError, sqlite3.Error, json.JSONDecodeError, ValueError):
            open_errors += 1
            continue
        for f in detect_signals(steps):
            sig = str(f["signal"])
            raw_counts[sig] += 1
            clean = scrub_text(str(f["excerpt"]).replace("\n", " "), extra_terms)
            fp = dedup_fingerprint(sig, clean)
            key = (sig, fp)
            db_sets[key].add(cid)
            if key not in grouped:
                item: dict[str, object] = {
                    "fingerprint": fp,
                    "signal": sig,
                    "raw_count": 1,
                    "source": source,
                    "db_prefix": cid[:8],
                    "day": day,
                    "step_idx": f["step_idx"],
                    "excerpt": clean,
                }
                if "assistant_excerpt" in f:
                    item["assistant_excerpt"] = scrub_text(str(f["assistant_excerpt"]).replace("\n", " "), extra_terms)
                    item["prior_ran_test"] = f["prior_ran_test"]
                    item["prior_tools"] = f["prior_tools"]
                grouped[key] = item
            else:
                grouped[key]["raw_count"] = int(grouped[key]["raw_count"]) + 1

    for key, item in grouped.items():
        item["unique_db_count"] = len(db_sets[key])

    by_signal: dict[str, list[dict[str, object]]] = defaultdict(list)
    for item in grouped.values():
        by_signal[str(item["signal"])].append(item)

    top_by_signal: dict[str, list[dict[str, object]]] = {}
    summary: dict[str, dict[str, int]] = {}
    for sig, items in sorted(by_signal.items()):
        items.sort(key=lambda x: (-int(x["unique_db_count"]), -int(x["raw_count"]), str(x["day"])))
        top_by_signal[sig] = items[:10]
        all_dbs_for_sig = set()
        for (s, fp), dset in db_sets.items():
            if s == sig:
                all_dbs_for_sig.update(dset)
        summary[sig] = {
            "raw_hits": int(raw_counts[sig]),
            "unique_patterns": len(items),
            "unique_dbs": len(all_dbs_for_sig),
        }

    report = {
        "window": {"start": FRONTIER_START, "end_excl": FRONTIER_END_EXCL},
        "dbs_scanned": len(dbs),
        "dbs_excluded_outside_window": excluded_window,
        "dbs_open_errors": open_errors,
        "summary_by_signal": summary,
        "top_by_signal": top_by_signal,
    }
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out_path),
        "dbs_scanned": len(dbs),
        "dbs_excluded_outside_window": excluded_window,
        "dbs_open_errors": open_errors,
        "summary_by_signal": summary,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
