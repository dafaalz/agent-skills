---
name: reflect-to-skill
description: Use when reflecting on conversation sessions, analyzing failure modes, bugs, or user corrections, and grafting preventive rules into agent skills to prevent recurrence. Don't use for generic session summaries without skill updates (use summarize), application code debugging (use systematic-debugging), or writing end-user documentation (use technical-writing).
---

# Reflect to skill

Distill failures, regressions, and user corrections from completed agent sessions into sharp, permanent rules across relevant agent skills.

## Overview

When an agent stumbles on a bug, generates an unintended UI defect, or receives course corrections from the user, the incident provides the exact failure envelope needed to harden instructions. This skill extracts those mechanics and grafts concrete invariants into existing or new skills so subsequent sessions never repeat the error.

<HARD-GATE>
Write-Target Boundary. Modify only `skills/<target>/SKILL.md` and `skills/<target>/references/*.md` in Author mode, and only after the user has reviewed the exact diff in `.agents/state/reflect-to-skill/<run_id>/diff.txt` and confirmed the graft. Writes under `.agents/state/reflect-to-skill/` are always permitted. Do not modify application source code, database schemas, or lockfiles during reflection. Never graft a rule selected by heuristic alone without user confirmation.

Before mutating any tracked skill file, copy each target file verbatim to `.agents/state/reflect-to-skill/<run_id>/<rel_flat>.before` and record its `shasum -a 256` digest in `manifest.json`. Roll back exclusively by restoring backed-up snapshots via `cp` and removing only newly created files recorded in `manifest.json`. Never run destructive tree restores or bulk clean commands over directories that may contain unrelated user work.
</HARD-GATE>

## Modes

Declare one operating mode and generate a unique `run_id` (`YYYYMMDDTHHMMSS_pid`) before executing Step 1:
- Author mode (default). Analyze session failures, generate diffs under `.agents/state/reflect-to-skill/<run_id>/`, obtain user confirmation, and apply verified patches. Run Steps 1 through 4 sequentially.
- Audit mode. Analyze session failures and emit `.agents/state/reflect-to-skill/<run_id>/proposed-patches.md` without mutating skill files. Run Steps 1 through 3 only and halt.

## Workflow

Follow these four steps in sequence.

### Step 1. Session failure extraction and evidence logging

Inspect conversation logs, user interventions, error logs, and git diffs to isolate concrete defects:
1. Locate user interventions and course corrections. Identify where the user flagged broken output or sent visual evidence of distorted UI.
2. When verifying a defect attributed to disk, inspect the live working tree first with `grep -Fn -- "$needle" "$path"` (passing `$needle` as a single-quoted literal or environment variable so `zsh` never expands metacharacters). Run `git log -S "$needle" --fixed-strings -- "$path"` only if the working tree does not match. Record `finding_id`, `string_searched`, `worktree_match`, `commit_hits`, and `verdict` (`worktree-defect`, `committed-defect`, or `paste-divergence`) in `.agents/state/reflect-to-skill/<run_id>/disambiguation.json`.
3. Cross-reference terminal output and diffs to capture the exact failing snippet or artifact.
4. Classify each defect into one failure class (`syntax-runtime`, `styling-rendering`, `execution-motion`, or `verification-gap`).

Completion criterion. `python3 -m json.tool .agents/state/reflect-to-skill/<run_id>/incident-log.json >/dev/null` exits with status 0.

### Step 2. Root cause mapping and skill routing

Trace each defect to the governing skill by scanning live skill frontmatter instead of a static subset:
1. Enumerate candidate skills and triggers directly from disk via `head -n 6 skills/*/SKILL.md` so all 37 repository skills remain discoverable.
2. Read the candidate `SKILL.md` and relevant `references/*.md` files directly from disk. Diagnose whether the failure came from a missing invariant, vague completion criterion, script-doc drift, or missing anti-pattern row.
3. Record `target_skill`, `target_files`, `target_section`, and `resolution_source` in `.agents/state/reflect-to-skill/<run_id>/target-resolution.json`. Require explicit user confirmation whenever two or more skills overlap.

Completion criterion. `python3 -m json.tool .agents/state/reflect-to-skill/<run_id>/target-resolution.json >/dev/null` exits with status 0.

### Step 3. Sharp rule synthesis

Draft rules using the standards from `writing-for-agents` and `unslop`:
1. Apply positive framing and leading words. Pair every negative prohibition with an immediate required action on the same line.
2. Structure anti-pattern additions using the standard schema: ID, Title, Pattern description, Why it fails, Concrete fix. Consult `references/grafting-recipes.md` for copy-paste templates when adding invariants and anti-pattern entries.
3. Enforce mechanical grounding. Specify exact CSS classes, attribute names, thresholds, or API patterns rather than general advice.
4. Verify anti-slop compliance. Require zero em dashes, zero en dashes, sentence case headings, active verbs, and zero conversational filler.

Completion criterion. Written candidate patch snippets drafted for every diagnosed failure, saved to `.agents/state/reflect-to-skill/proposed-patches.md`.

### Step 4. Budget check, two-phase grafting, and verification

Graft candidate rules into target files using a pre-image-checked two-phase protocol.

#### Phase 1. Propose

1. Confirm every modified `SKILL.md` remains at most 250 lines (`<= 250`) per `AGENTS.md`. Move extended catalogues into `references/` when needed.
2. Snapshot each target file to `.agents/state/reflect-to-skill/<run_id>/` with its `shasum -a 256` digest in `manifest.json`, and write the proposed version beside it.
3. Generate the unified diff without failing on exit code 1:
   ```zsh
   diff -u "$before" "$proposed" > "$diff_out"
   diff_rc=$?
   test "$diff_rc" -le 1
   ```

#### Phase 2. Apply and verify

1. On explicit user confirmation, verify each live target file still matches its `manifest.json` `shasum -a 256` digest, then atomically replace it from `$proposed`.
2. Run `python3 skills/review-a-skill/scripts/lint_skill.py skills/<target>`.
3. Write `lint_exit_code`, `line_count`, and snapshot rollback paths to `.agents/state/reflect-to-skill/<run_id>/verification.json`.

Completion criterion. `lint_skill.py` exits with status 0, `wc -l < skills/<target>/SKILL.md` is at most 250, and `python3 -m json.tool .agents/state/reflect-to-skill/<run_id>/verification.json >/dev/null` exits with status 0.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
|---|---|---|---|---|
| RTS-1 | Vague rule graft | Adds "Be more careful" or "Always check layout" without trigger | Agent cannot act on instruction and failure recurs | Specify exact prohibited action and concrete permitted alternative |
| RTS-2 | Unbounded growth | Grafts rules without pruning until skill exceeds 250 lines | Context budget blowout degrades model compliance | Move extended catalogues and recipes into `references/` |
| RTS-3 | Redundant skill creation | Creates a new skill instead of patching existing governing skill | Fragments discovery and duplicates rules across repo | Graft into the existing domain skill |
| RTS-4 | Unpaired prohibition | Adds "Never do X" without specifying permitted alternative | Paralyzes agent when edge case demands action | Pair every prohibition with an immediate required alternative |
| RTS-5 | Heuristic routing | Selects target skill by keyword match without verification | Rules land in wrong skills and remain undiscovered | Confirm target path via explicit lookup or user decision |
| RTS-6 | Unsandboxed mutation | Overwrites skill files directly without backup or diff preview | Corrupts governing skills for subsequent sessions | Enforce two-phase propose/diff/confirm protocol with rollback |
| RTS-7 | Validator conflict of interest | Edits `skills/review-a-skill/scripts/lint_skill.py` in the same commit as grafted rules | Newly grafted rules pass only because the validator was weakened | Separate validator edits into a dedicated Conventional Commit with `--self-test` fixtures per `AGENTS.md` |

## Boundary isolation

Execute skill grafting exclusively on skill directories (such as `skills/` or `.agents/skills/`). Never alter application project files, database migrations, or test files during a skill reflection run.

Keep code fences, backticked tokens, and syntax samples exact. Apply prose rules only to explanatory instructions.

## Quick audit checklist

Run this check before finishing any reflection task:

| Check | Passing condition |
|---|---|
| Evidence grounded | Every drafted rule links directly to a concrete bug or user correction from session |
| Routing verified | Correct governing skill identified via explicit lookup and recorded in JSON |
| Budget maintained | Main `SKILL.md` of target skills remains strictly under 250 lines |
| Sharp framing | Every prohibition paired with an explicit positive action on the same line |
| Anti-slop clean | Zero em dashes, zero en dashes, sentence case headings, and active voice |
| Anti-patterns | Anti-pattern table adheres to 5-column schema with stable IDs |
| Two-phase protocol | Backup taken, diff generated, user confirmed, and linter verified |
