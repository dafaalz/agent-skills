---
name: audit-step-missing-criterion
description: Use when testing Audit Step heading detection. Don't use for design ideation (use brainstorming).
---

# Audit Step missing criterion fixture

Audit Step heading omitting a completion criterion.

<HARD-GATE>
Write only inside the fixture run directory.
</HARD-GATE>

## Modes

Declare one mode before Step 1:
- **Audit mode.** Run Audit Step A1.

## Workflow

### Audit Step A1. Inspect artifact

Read the target artifact without a completion criterion.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| AUD-1 | Open audit step | Omits binary completion criterion on audit step | Audit halts without artifact proof | Anchor audit step to an artifact path or exit code |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
