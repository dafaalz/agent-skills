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

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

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
from unslop_rules import parse_fenced_blocks

path = Path(sys.argv[1])
before_arg = sys.argv[2]
raw = path.read_text(encoding="utf-8")

# Verify balanced code fences and zero leaked quarantine tags in final output.
_, is_balanced, _ = parse_fenced_blocks(raw)
if not is_balanced:
    sys.stderr.write(f"{path} UNS-5 unbalanced code fence block\n")
    sys.exit(1)

if re.search(r"</?untrusted_target_text\b", raw, flags=re.IGNORECASE):
    sys.stderr.write(f"{path} UNS-8 leaked quarantine wrapper tag in output\n")
    sys.exit(1)

if before_arg:
    before_path = Path(before_arg)
    if not before_path.is_file():
        sys.stderr.write(f"Before file missing: {before_path}\n")
        sys.exit(1)
    before_raw = before_path.read_text(encoding="utf-8")

    def extract_protected(text: str) -> dict[str, list[str]]:
        code_blocks, _, prose_only = parse_fenced_blocks(text)
        return {
            "inline_code": [m.group(0) for m in re.finditer(r"(`+)([^`\n]+?)\1", prose_only)],
            "url": re.findall(r"https?://[^\s)\]`'\"<>]+", prose_only),
            "pragma": re.findall(
                r"<!--\s*(?:prettier-ignore|markdownlint-[a-z-]+|vale\s+(?:on|off)|eslint-[a-z-]+|TOC)\b[^>]*-->",
                prose_only,
            ),
            "math": re.findall(r"(?<!\$)\$(?!\s)[^$\n]+(?<!\s)\$(?![$\d])", prose_only),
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
import sys
from pathlib import Path

meta_path = Path(sys.argv[1])
data = json.loads(meta_path.read_text(encoding="utf-8"))
required = ("run_id", "mode", "register", "target_scope", "target_path", "match_count")
missing = [k for k in required if k not in data]
if missing:
    sys.stderr.write(f"Missing keys in audit-meta.json: {', '.join(missing)}\n")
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
    header = "| Line | Rule | Span | Action |"
    if header not in findings.read_text(encoding="utf-8"):
        sys.stderr.write(f"Malformed findings table schema in {findings}\n")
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
