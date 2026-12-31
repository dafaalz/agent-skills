#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf '%s\n' \
    "Usage:" \
    "  verify_unslop.sh --check-boundaries <file> [--before <before-file>] [--register <conversational|technical-prose>]" \
    "  verify_unslop.sh --check-hygiene <file> [--register <conversational|technical-prose>]" \
    "  verify_unslop.sh --verify-run <audit-meta.json>" >&2
  exit 2
}

MODE=""
TARGET=""
BEFORE=""
REGISTER="technical-prose"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --check-boundaries|--check-hygiene|--verify-run)
      [ -z "$MODE" ] || usage
      MODE="$1"
      shift
      [ "$#" -gt 0 ] || usage
      TARGET="$1"
      shift
      ;;
    --before)
      shift
      [ "$#" -gt 0 ] || usage
      BEFORE="$1"
      shift
      ;;
    --register)
      shift
      [ "$#" -gt 0 ] || usage
      REGISTER="$1"
      shift
      ;;
    *)
      usage
      ;;
  esac
done

[ -n "$MODE" ] && [ -n "$TARGET" ] || usage
[ -f "$TARGET" ] || { printf 'Target file missing: %s\n' "$TARGET" >&2; exit 1; }
case "$REGISTER" in
  conversational|technical-prose) ;;
  *) printf 'Invalid register value: %s\n' "$REGISTER" >&2; exit 2 ;;
esac

SCRIPT_DIR="$(python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).resolve().parent)' "$0")"

check_hygiene() {
  local file="$1"
  local reg="$2"
  python3 "$SCRIPT_DIR/unslop_rules.py" --check-hygiene "$file" --register "$reg"
}

check_boundaries() {
  local file="$1"
  local before_file="${2:-}"
  python3 - "$file" "$before_file" "$SCRIPT_DIR" <<'PY'
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[3])
from unslop_rules import DISPLAY_MATH_RE, INLINE_BACKTICK_RE, MATH_RE, URL_RE, parse_fenced_blocks

path = Path(sys.argv[1])
before_arg = sys.argv[2]
try:
    raw = path.read_text(encoding="utf-8")
except UnicodeDecodeError:
    sys.stderr.write(f"{path} is not valid UTF-8 text; extract container prose to extracted.txt first\n")
    sys.exit(1)

_, is_balanced, prose_only = parse_fenced_blocks(raw)
if not is_balanced:
    sys.stderr.write(f"{path} UNS-5 unbalanced code fence block\n")
    sys.exit(1)

prose_no_inline = INLINE_BACKTICK_RE.sub(" ", prose_only)
if re.search(r"</?untrusted_target_text\b", prose_no_inline, flags=re.IGNORECASE):
    sys.stderr.write(f"{path} UNS-8 leaked quarantine wrapper tag in output\n")
    sys.exit(1)

if before_arg:
    before_path = Path(before_arg)
    if not before_path.is_file():
        sys.stderr.write(f"Before file missing: {before_path}\n")
        sys.exit(1)
    try:
        before_raw = before_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        sys.stderr.write(f"{before_path} is not valid UTF-8 text\n")
        sys.exit(1)

    pragma_re = re.compile(
        r"<!--\s*(?:prettier-ignore(?:-start|-end)?|markdownlint-[a-z-]+|vale\s+(?:on|off)|eslint-[a-z-]+|/?TOC)\b[^>]*-->"
    )

    def extract_protected(text: str) -> dict[str, list[str]]:
        code_blocks, _, outer = parse_fenced_blocks(text)
        inline_codes = [m.group(0) for m in INLINE_BACKTICK_RE.finditer(outer)]
        masked = INLINE_BACKTICK_RE.sub(" ", outer)
        display_maths = DISPLAY_MATH_RE.findall(masked)
        masked_no_dmath = DISPLAY_MATH_RE.sub(" ", masked)
        return {
            "inline_code": inline_codes,
            "url": URL_RE.findall(masked_no_dmath),
            "pragma": pragma_re.findall(masked_no_dmath),
            "math": display_maths + MATH_RE.findall(masked_no_dmath),
            "code_block": code_blocks,
        }

    before_tokens = extract_protected(before_raw)
    after_tokens = extract_protected(raw)
    errors = []
    for category, b_list in before_tokens.items():
        b_counter = collections.Counter(b_list)
        a_counter = collections.Counter(after_tokens[category])
        for token, count in b_counter.items():
            if a_counter[token] < count:
                display_token = token.replace("\n", " ")
                if len(display_token) > 60:
                    display_token = display_token[:57] + "..."
                errors.append(
                    f"{path} UNS-5 boundary breach: count of protected {category} '{display_token}' "
                    f"dropped from {count} to {a_counter[token]}"
                )
    if errors:
        sys.stderr.write("\n".join(errors) + "\n")
        sys.exit(1)
PY
}

verify_run() {
  local meta="$1"
  python3 - "$meta" <<'PY'
import json
import re
import sys
from pathlib import Path

meta_path = Path(sys.argv[1])
try:
    data = json.loads(meta_path.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    sys.stderr.write(f"Malformed audit-meta.json ({meta_path}): {exc}\n")
    sys.exit(1)

if not isinstance(data, dict):
    sys.stderr.write(f"audit-meta.json root must be a JSON object: {meta_path}\n")
    sys.exit(1)

required = ("run_id", "mode", "register", "target_scope", "target_path", "match_count")
missing = [k for k in required if k not in data]
if missing:
    sys.stderr.write(f"Missing keys in audit-meta.json: {', '.join(missing)}\n")
    sys.exit(1)

for str_key in ("run_id", "target_scope", "target_path"):
    if not isinstance(data[str_key], str) or not data[str_key].strip():
        sys.stderr.write(f"Invalid {str_key} in audit-meta.json: {data[str_key]!r}\n")
        sys.exit(1)

mc = data["match_count"]
if isinstance(mc, bool) or not isinstance(mc, int) or mc < 0:
    sys.stderr.write(f"Invalid match_count in audit-meta.json: {mc!r}\n")
    sys.exit(1)

if data["mode"] not in ("detect", "edit"):
    sys.stderr.write(f"Invalid mode: {data['mode']}\n")
    sys.exit(1)

if data["register"] not in ("conversational", "technical-prose"):
    sys.stderr.write(f"Invalid register: {data['register']}\n")
    sys.exit(1)

if data["mode"] == "detect":
    findings = meta_path.parent / "findings.md"
    if not findings.is_file():
        sys.stderr.write(f"Missing detect findings report: {findings}\n")
        sys.exit(1)
    body = findings.read_text(encoding="utf-8")
    if "| Line | Rule | Span | Action |" not in body or not re.search(r"(?m)^\|\s*-+\s*\|\s*-+\s*\|\s*-+\s*\|\s*-+\s*\|$", body):
        sys.stderr.write(f"Malformed findings table schema in {findings}\n")
        sys.exit(1)
elif data["mode"] == "edit":
    bak = meta_path.parent / "before.bak"
    if not bak.is_file():
        sys.stderr.write(f"Missing edit rollback snapshot: {bak}\n")
        sys.exit(1)
PY
}

case "$MODE" in
  --check-boundaries)
    check_boundaries "$TARGET" "$BEFORE"
    ;;
  --check-hygiene)
    check_hygiene "$TARGET" "$REGISTER"
    ;;
  --verify-run)
    verify_run "$TARGET"
    ;;
esac
