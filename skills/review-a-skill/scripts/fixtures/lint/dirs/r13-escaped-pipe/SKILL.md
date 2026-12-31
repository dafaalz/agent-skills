---
name: r13-escaped-pipe
description: Use when testing R13 escaped and backticked pipes. Don't use for design ideation (use brainstorming).
---

# R13 escaped pipe edge fixture

Valid five-column row using escaped and backticked pipes.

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
| ESC-1 | Pipe syntax | Uses literal cmd1 \| cmd2 outside code and `a | b` inside backticks | Naive split counts extra cells | Parse pipes outside backticks and preserve escaped pipes |

## Boundary isolation

Keep edits confined to declared target files.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Verification | Verification command exits `0` |
