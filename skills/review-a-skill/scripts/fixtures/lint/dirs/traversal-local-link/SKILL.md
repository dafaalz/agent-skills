---
name: traversal-local-link
description: Use when testing relative traversal link rejection. Don't use for design ideation (use brainstorming).
---

# Traversal local link fixture

Links via parent traversal to an existing sibling fixture outside this skill directory.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Reference quick routing

| Target scope | File | Load trigger |
| --- | --- | --- |
| Escaped sibling | [Escaped](../valid-skill/SKILL.md) | Should fail containment check |

## Workflow

### Step 1. Run check

Execute the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| TLL-1 | Traversal escape | Links outside skill directory with parent segments | Breaks self-contained skill portability | Keep local links strictly inside the skill root |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
