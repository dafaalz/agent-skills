---
name: leaky-skill
description: Use when auditing archives or running tests. Don't use for unrelated prose rewrites.
---

# Leaky skill

Example global skill containing project-specific graft leaks.

<HARD-GATE>
Write-Target Boundary. Read files only and write zero tracked application files.
</HARD-GATE>

## Modes

- **Audit mode (default).** Run Step 1 read-only.

## Workflow

### Step 1. Check archive safety

Extract archives with `ditto -x -k` after checking `bsdtar -tvf` and `NSURLIsSymbolicLinkKey`, and reject wrong hardware presets during broken player flows.

Completion criterion. Archive check command exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| LK-1 | Unchecked archive | Extracts untrusted zips with `ditto -x -k` | Allows symlink traversal | Inspect with `bsdtar -tvf` and `NSURLIsSymbolicLinkKey` |

## Boundary isolation

Apply checks read-only without mutating application source files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Archive safety | Archive inspection command exits `0` |
