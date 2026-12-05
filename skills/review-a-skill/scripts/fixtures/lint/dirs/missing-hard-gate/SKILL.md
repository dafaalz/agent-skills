---
name: missing-hard-gate
description: Use when testing missing hard-gate detection. Don't use for design ideation (use brainstorming).
---

# Missing hard gate fixture

This fixture mentions `<HARD-GATE>` and `</HARD-GATE>` only inside inline code spans.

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
| MHG-1 | Missing gate | Omits declarative hard-gate tag block | Unbounded writes occur | Add explicit hard-gate tags before workflow steps |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
