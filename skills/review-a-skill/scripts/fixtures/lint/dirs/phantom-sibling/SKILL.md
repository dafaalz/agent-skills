---
name: phantom-sibling
description: Use when testing phantom sibling rejection. Don't use for nonexistent tasks (use nonexistent-skill-xyz).
---

# Phantom sibling fixture

Cites a nonexistent sibling skill inside Don't use for.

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
| PHS-1 | Phantom sibling | References a missing skill name in frontmatter | Agent routes to absent skill | Cite an existing sibling skill directory |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
