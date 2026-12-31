#!/usr/bin/env bash
# Bisection script to find which test creates unwanted files/state
# Usage: ./find-polluter.sh <file_or_dir_to_check> <test_pattern>
# Example: ./find-polluter.sh '.git' 'src/**/*.test.ts'

set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <file_to_check> <test_pattern>" >&2
  echo "Example: $0 '.git' 'src/**/*.test.ts'" >&2
  exit 1
fi

POLLUTION_CHECK="$1"
TEST_PATTERN="$2"

if ! command -v npm >/dev/null 2>&1; then
  echo "ERROR: npm not found in PATH" >&2
  exit 2
fi

if [ -e "$POLLUTION_CHECK" ]; then
  echo "ERROR: Pollution already exists before running any test: $POLLUTION_CHECK" >&2
  echo "Remove it first before bisecting." >&2
  exit 2
fi

# Normalize globstar pattern for BSD find -path (where * matches / and paths start with ./)
NORM_PATTERN="${TEST_PATTERN#./}"
NORM_PATTERN="${NORM_PATTERN//\/\*\*\//\/}"
NORM_PATTERN="${NORM_PATTERN/#\*\*\//*}"
NORM_PATTERN="${NORM_PATTERN//\*\*/*}"
FIND_PATTERN="./${NORM_PATTERN}"

echo "Searching for test that creates: $POLLUTION_CHECK"
echo "Test pattern: $TEST_PATTERN (find -path: $FIND_PATTERN)"
echo ""

TEST_FILES=()
while IFS= read -r f; do
  if [ -n "$f" ]; then
    TEST_FILES+=("$f")
  fi
done < <(find . -type f -path "$FIND_PATTERN" | LC_ALL=C sort)

TOTAL="${#TEST_FILES[@]}"
if [ "$TOTAL" -eq 0 ]; then
  echo "ERROR: No test files matched pattern: $TEST_PATTERN" >&2
  exit 2
fi

echo "Found $TOTAL test files"
echo ""

COUNT=0
RUNNER_LOG="$(mktemp "${TMPDIR:-/tmp}/find_polluter_log.XXXXXX")"
trap 'rm -f "$RUNNER_LOG"' EXIT
for TEST_FILE in "${TEST_FILES[@]}"; do
  COUNT=$((COUNT + 1))
  echo "[$COUNT/$TOTAL] Testing: $TEST_FILE"
  RC=0
  npm test -- "$TEST_FILE" >"$RUNNER_LOG" 2>&1 || RC=$?
  if [ "$RC" -eq 126 ] || [ "$RC" -eq 127 ] || grep -q "Missing script:" "$RUNNER_LOG"; then
    echo "ERROR: Test runner failed (exit $RC) on $TEST_FILE:" >&2
    cat "$RUNNER_LOG" >&2
    exit 2
  fi

  if [ -e "$POLLUTION_CHECK" ]; then
    echo ""
    echo "FOUND POLLUTER!"
    echo "   Test: $TEST_FILE"
    echo "   Created: $POLLUTION_CHECK"
    echo ""
    ls -la "$POLLUTION_CHECK"
    exit 1
  fi
done

echo ""
echo "No polluter found, all $TOTAL tests clean."
exit 0
