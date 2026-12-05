---
name: colon-valid-literals
description: Use when testing valid technical colon literals on SKILL.md. Don't use for design ideation (use brainstorming).
---

# Colon valid literals fixture

<!-- rule-id: CVL-01 -->

Keep contrast at 4.5:1 or 3:1, verify logs at 10:30, inspect app.py:42, and consult https://agentskills.io/specification for reference.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Workflow

### Step 1. Run check

Verify these items:
- Exit code `0`.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| CVL-1 | Broken literal | Rejects valid technical ratios or line refs | Causes false positives on technical docs | Allow ratios, timestamps, URLs, and file line refs |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
