---
name: graft-leak-positive
description: Use when auditing archives or running integration checks. Don't use for unrelated prose rewrites.
---

# Graft leak positive fixture

Global skill fixture using portable archive and test wording.

<HARD-GATE>
Read files only and write zero application files.
</HARD-GATE>

## Modes

- **Audit mode (default).** Run Step 1 read-only.

## Workflow

### Step 1. Check archive safety

Preflight archive entries against traversal and symlinks using platform-supported archive inspection, extract into an isolated staging directory, and test runtime entrypoints with live caller inputs.

Completion criterion. Archive check command exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| GL-1 | Unchecked archive | Extracts untrusted archives directly into live directories | Allows traversal and symlink escape | Inspect entries, extract to isolated staging, and verify canonical paths |

## Boundary isolation

Apply checks read-only without mutating application files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Archive safety | Archive inspection command exits `0` |
