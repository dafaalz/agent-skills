---
name: colon-mid-sentence
description: Use when testing mid-sentence colon rejection on SKILL.md. Don't use for design ideation (use brainstorming).
---

# Colon mid-sentence fixture

Run the suite carefully: every defect must fail loudly.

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
| CMS-1 | Mid-sentence colon | Uses a rhetorical colon inside running prose | Mimics staged AI phrasing | Split the sentence with a period or semicolon |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
