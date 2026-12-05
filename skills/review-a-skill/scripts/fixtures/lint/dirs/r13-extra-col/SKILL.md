---
name: r13-extra-col
description: Use when testing R13 six-column row rejection. Don't use for design ideation (use brainstorming).
---

# R13 extra column fixture

Anti-patterns table row with six columns.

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

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| EXT-1 | Extra cell | Adds an unescaped extra pipe column | Corrupts column schema | Remove the extra pipe column | Stray column |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
