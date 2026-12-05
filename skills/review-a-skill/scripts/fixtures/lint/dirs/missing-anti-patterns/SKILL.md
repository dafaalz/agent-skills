---
name: missing-anti-patterns
description: Use when testing required Anti-patterns detection. Don't use for design ideation (use brainstorming).
---

# Missing anti-patterns fixture

Skill lacking an Anti-patterns section.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Workflow

### Step 1. Run check

Execute the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
