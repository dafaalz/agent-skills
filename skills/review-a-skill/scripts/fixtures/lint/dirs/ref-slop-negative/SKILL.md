---
name: ref-slop-negative
description: Use when testing reference slop detection. Don't use for design ideation (use brainstorming).
---

# Reference slop negative fixture

Loads [references/bad.md](references/bad.md) during Step 1.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Workflow

### Step 1. Run check

Consult `references/bad.md` and run the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| RSN-1 | Reference slop | Leaves banned slop words inside reference manuals | Bypasses main file linter | Scan references for banned slop terms |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
