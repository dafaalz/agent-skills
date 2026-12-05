---
name: ref-replacement-table-edge
description: Use when testing lexical replacement table exemptions in references. Don't use for design ideation (use brainstorming).
---

# Reference replacement table edge fixture

Loads [references/ste.md](references/ste.md) during Step 1.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Workflow

### Step 1. Run check

Consult `references/ste.md` and run the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| RTE-1 | Table false positive | Flags banned words listed inside unapproved-word glossaries | Breaks lexical replacement references | Skip banned word scan on column zero of unapproved-word tables |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
