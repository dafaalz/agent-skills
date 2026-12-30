---
name: graft-leak-edge
description: Use when documenting fenced shell examples. Don't use for unrelated prose rewrites.
---

# Graft leak edge fixture

Global skill fixture verifying fenced code blocks remain ignored by prose graft checks.

<HARD-GATE>
Read files only and write zero application files.
</HARD-GATE>

## Modes

- **Audit mode (default).** Run Step 1 read-only.

## Workflow

### Step 1. Inspect examples

Use `tarfile` entry checks in portable scripts; platform examples stay isolated inside fenced blocks:

```zsh
# Local macOS example only
bsdtar -tvf archive.zip
```

Completion criterion. Inspection command exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| GL-1 | Unchecked archive | Extracts untrusted archives directly into live directories | Allows traversal and symlink escape | Inspect entries before extraction into staging |

## Boundary isolation

Apply checks read-only without mutating application files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Archive safety | Inspection command exits `0` |
