---
name: ref-math-edge
description: Use when testing LaTeX math masking in references. Don't use for design ideation (use brainstorming).
---

# Reference math edge fixture

Loads [references/math.md](references/math.md) during Step 1.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Workflow

### Step 1. Run check

Consult `references/math.md` and run the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| RME-1 | Math false positive | Flags minus operators inside LaTeX math as dashes | Breaks valid physics formulas | Mask display and inline LaTeX math spans before dash checks |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
