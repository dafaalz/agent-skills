---
name: modes-after-step1
description: Use when testing modes section ordering detection. Don't use for design ideation (use brainstorming).
---

# Modes after Step 1 fixture

Places modes after the first step heading.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Workflow

### Step 1. Run check

Execute the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Modes

Declare one mode:
- **Default mode.** Run Step 1.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| MAS-1 | Late modes | Declares modes after Step 1 begins | Agent commits to wrong branch | Place modes declaration before Step 1 |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
