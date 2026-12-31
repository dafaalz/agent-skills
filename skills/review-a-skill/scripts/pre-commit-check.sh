#!/bin/sh
# Validator Independence Rule: reject commits touching both Skill content and Validator/test classes.
set -eu
staged=$(git -c core.quotepath=false diff --cached --name-only --no-renames)
[ -n "$staged" ] || exit 0

SKILL_RE='^skills/[^/]+/(SKILL\.md|references/.*\.md)$'
VALIDATOR_RE='^(skills/review-a-skill/scripts/|skills/[^/]+/tests/|tests/|evals/graders/|scripts/verify_skills\.py$|\.github/workflows/validate\.yml$|skills/[^/]+/fixtures/.*\.(test|spec)\.(ts|js|cjs|mjs)$|skills/[^/]+/scripts/(.*lint[^/]*\.py|validate[^/]*|verify_[^/]*\.(py|sh)|test_[^/]*\.py|unslop_rules\.py|run_receipt\.py|package_prompt\.py|audit_response\.py|report-schema\.json)$)'

has_skill=0
printf '%s\n' "$staged" | grep -Eq "$SKILL_RE" && has_skill=1 || {
    rc=$?
    [ "$rc" -eq 1 ] || { echo "Validator Independence Rule: grep error ($rc)" >&2; exit "$rc"; }
}
has_val=0
printf '%s\n' "$staged" | grep -Eq "$VALIDATOR_RE" && has_val=1 || {
    rc=$?
    [ "$rc" -eq 1 ] || { echo "Validator Independence Rule: grep error ($rc)" >&2; exit "$rc"; }
}

if [ "$has_skill" -eq 1 ] && [ "$has_val" -eq 1 ]; then
    echo "Validator Independence Rule: commit cannot touch both skill content and validator/test files" >&2
    exit 1
fi
