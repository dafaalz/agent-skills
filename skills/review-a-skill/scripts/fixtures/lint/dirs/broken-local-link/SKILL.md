---
name: broken-local-link
description: Use when testing broken local markdown links. Don't use for design ideation (use brainstorming).
---

# Broken local link fixture

Links to a missing local asset with anchor fragment.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Default mode.** Run Step 1.

## Reference quick routing

| Target scope | File | Load trigger |
| --- | --- | --- |
| Helper script | [scripts/missing-helper.py](scripts/missing-helper.py#L1) | Load during Step 1 |

## Workflow

### Step 1. Run check

Execute the check.

Completion criterion. `python3 check.py` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| BLL-1 | Broken link | Links to a relative script absent on disk | Subagent reads missing path | Point links only to verified local files |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
