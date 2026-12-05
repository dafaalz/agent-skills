#!/bin/sh
# Validator Independence Rule: reject commits touching both Skill content and Validator/test classes.
staged=$(git diff --cached --name-only --no-renames) || exit 1
[ -n "$staged" ] || exit 0

SKILL_RE='^skills/[^/]+/(SKILL\.md|references/.*\.md)$'
VALIDATOR_RE='^(skills/review-a-skill/scripts/|skills/[^/]+/tests/|tests/|scripts/verify_skills\.py$|\.github/workflows/validate\.yml$|skills/[^/]+/fixtures/.*\.(test|spec)\.(ts|js|cjs|mjs)$|skills/[^/]+/scripts/(.*lint[^/]*\.py|validate[^/]*|verify_[^/]*\.(py|sh)|test_[^/]*\.py|run_receipt\.py|package_prompt\.py|audit_response\.py|report-schema\.json)$)'

if printf '%s\n' "$staged" | grep -Eq "$SKILL_RE" \
   && printf '%s\n' "$staged" | grep -Eq "$VALIDATOR_RE"; then
    echo "Validator Independence Rule: commit cannot touch both skill content and validator/test files" >&2
    exit 1
fi
