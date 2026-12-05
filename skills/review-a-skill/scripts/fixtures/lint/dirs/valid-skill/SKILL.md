---
name: valid-skill
description: Use when verifying full-skill linter fixture compliance. Don't use for design ideation (use brainstorming).
---

# Valid fixture skill

Minimal valid full-skill fixture exercising every structural invariant.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Workflow

### Step 1. Run check

Execute the deterministic verification command.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| VAL-1 | Skipped check | Omits required verification command before closing | Regressions ship undetected | Run the verification command and inspect exit code |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
