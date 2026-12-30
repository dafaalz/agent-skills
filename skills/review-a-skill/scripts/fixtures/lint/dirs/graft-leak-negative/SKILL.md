---
name: graft-leak-negative
description: Use when auditing archives or running tests. Don't use for unrelated prose rewrites.
---

# Graft leak negative fixture

Global skill fixture containing macOS-only platform command and API graft leaks.

<HARD-GATE>
Read files only and write zero application files.
</HARD-GATE>

## Modes

- **Audit mode (default).** Run Step 1 read-only.

## Workflow

### Step 1. Check archive safety

Extract archives with `ditto -x -k` after checking `bsdtar -tvf` and `NSURLIsSymbolicLinkKey`.

Completion criterion. Archive check command exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| GL-1 | Unchecked archive | Extracts untrusted zips blindly | Allows symlink traversal | Inspect archive entries before extraction |

## Boundary isolation

Apply checks read-only without mutating application files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Archive safety | Archive inspection command exits `0` |
