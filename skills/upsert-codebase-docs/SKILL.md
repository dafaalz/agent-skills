---
name: upsert-codebase-docs
description: Use when creating or updating AGENTS.md, CODEBASE.md, and GLOSSARY.md documentation files for a project, auditing documentation drift against git changes, or bootstrapping agent instructions for new repositories. Don't use for writing user guides (use technical-writing), product changelogs, or external API documentation (use technical-writing).
allowed-tools: Read Write Edit Glob Grep Bash
---

# Upsert codebase docs

Create and maintain concise operational documentation files for AI coding agents and developers. This skill governs the generation and incremental synchronization of `AGENTS.md`, `CODEBASE.md`, and project domain definitions in `GLOSSARY.md`.

<HARD-GATE>
Write-Target Boundary. Modify only `AGENTS.md`, `CLAUDE.md`, `CODEBASE.md`, and `GLOSSARY.md`. Never modify application source code, configuration files, test suites, or database migrations while updating documentation.

Before modifying an existing `AGENTS.md`, write a timestamped backup to `.agents/state/upsert-codebase-docs/backups/AGENTS.md.<timestamp>.bak` and generate a diff. Require user confirmation before overwriting any existing documentation file. Never truncate an existing `AGENTS.md` without explicit user confirmation.
</HARD-GATE>

## Modes

Declare the active operating mode before executing any steps:
- Mode 1: Greenfield bootstrap (applies when target documentation files do not exist). Run Steps 1 through 6 sequentially.
- Mode 2: Incremental drift synchronization (applies when target documentation files exist). Run Steps 1 through 6 sequentially with Step 2 contradiction audit, backup creation, preservation of custom developer rules, and Step 6 `diff -u` audit.
- Mode 3: Dry-run drift audit. Run Steps 1, 2, and 6 only. Emit `.agents/state/upsert-codebase-docs/contradiction-audit.md` and `.agents/state/upsert-codebase-docs/drift-report.md` without modifying documentation files on disk.

## Principles and constraints

1. Budget limits. Keep `AGENTS.md` within 150 lines, and keep `CODEBASE.md` within 250 lines.
2. Progressive disclosure. Move subsystem specifications exceeding 30 lines to `.agents/references/` rather than cluttering root files.
3. Ubiquitous language. Maintain core business terms in `GLOSSARY.md` to prevent synonym cycling across agent sessions.
4. Anti-slop and punctuation. Zero em dashes, zero en dashes, and zero hyphens acting as dashes. Restrict colons to introducing lists, tables, or code blocks. Never use mid-sentence colons or pseudo-labels.
5. Positive operational framing. Pair every negative constraint immediately with a concrete positive action.
6. Single source of truth. Rely on environment files and live terminal commands rather than copying static code into documentation.

## Workflow

Follow these six steps in sequence:

### Step 1. Workspace topology and stack profiling

Inspect the target repository to determine structure and technology stack before creating or editing files:
1. Execute the topology detection script to profile manifests:
   ```bash
   bash scripts/scan-topology.sh .
   ```
2. Classify repository topology using `references/topology-detection.md`: single-root application, multi-tier decoupled architecture, or monorepo workspace.
3. Inspect stack manifests and environment files using `references/stack-profilers.md` to identify runtime versions, framework, database driver, test runners, and linters.

Completion criterion. `.agents/state/upsert-codebase-docs/topology.json` exists on disk with detected topology, runtime versions, and identified manifests.

### Step 2. Operational mode selection and contradiction audit

Determine whether to run greenfield generation, incremental drift synchronization, or dry-run audit, and verify inherited claims against live code:
1. Inspect target directories for existing documentation files to confirm active mode.
2. When existing `AGENTS.md` or `CODEBASE.md` files exist (Mode 2 or Mode 3), execute a **contradiction audit** before summarizing or drafting. Extract every behavioral claim (threading or scheduler architecture, memory or buffer model, env flag behavior, and verification commands) and check actual symbols in `src/`, `tools/`, and `tests/` via direct file reads and `grep`. Record each item as `CONFIRMED` or `CONTRADICTED` with `file.ext:line` proof in `.agents/state/upsert-codebase-docs/contradiction-audit.md` per `references/drift-heuristics.md`. Never copy old architectural claims unverified.
3. If Mode 2 is selected, check for drift indicators including new migrations, modified routes, added dependencies, or verification staleness exceeding 4 weeks per `references/drift-heuristics.md`.
4. If Mode 3 is selected, compile drift and contradiction findings into `.agents/state/upsert-codebase-docs/drift-report.md` and halt.
5. Resolve profile ambiguities through clarifying questions with concrete options.

Completion criterion. Target mode is logged in `.agents/state/upsert-codebase-docs/mode-plan.json`, and in Mode 2 or Mode 3 `.agents/state/upsert-codebase-docs/contradiction-audit.md` records disk-verified `CONFIRMED` or `CONTRADICTED` statuses for every inherited claim.

### Step 3. User alignment and backup gate

Present discovery summary to the user, take backups of all pre-existing target docs, and secure confirmation before modifying files on disk:
1. When existing `AGENTS.md`, `CODEBASE.md`, or `GLOSSARY.md` files exist, write timestamped backups (`<file>.<timestamp>.bak`) to `.agents/state/upsert-codebase-docs/backups/`.
2. Present discovery brief covering detected stack, contradiction audit mismatches, target files, proposed commands, and core architectural patterns.
3. Pause for explicit user confirmation before writing changes to disk.

Completion criterion. User confirms discovery brief, and backup files exist in `.agents/state/upsert-codebase-docs/backups/` for every pre-existing documentation target.

### Step 4. Drafting AGENTS.md

Assemble operational instructions in `AGENTS.md` strictly within the 150-line limit. Consult `references/agents-standard.md` for section anatomy:
1. In Mode 1, write mandatory sections: heading, project context, documentation map, commands cheatsheet, critical rules, non-default conventions, and definition of done.
2. In Mode 2, preserve existing custom guidelines:
   - Retain all manual developer instructions and custom rules.
   - Update only commands or conventions that changed based on manifest updates.
   - If an existing file exceeds 150 lines, extract secondary domain notes into `.agents/references/` rather than deleting developer guidance.
   - Maintain total file length within 150 lines.

Completion criterion. `AGENTS.md` written to disk with verified commands, zero dangling negative rules, and total line count within 150 lines.

### Step 5. Drafting CODEBASE.md and GLOSSARY.md

Assemble technical architectural reference in `CODEBASE.md` strictly within the 250-line limit. Consult `references/codebase-standard.md` for notation rules:
1. Write or update core sections: verification metadata, technology stack table, ASCII architecture data flow diagram, annotated directory layout, and domain model pointers.
2. In Mode 2, refresh content bounded by `<!-- BEGIN AUTO GENERATED: <SECTION> -->` and `<!-- END AUTO GENERATED: <SECTION> -->` delimiters while preserving manual prose. Update verification timestamp to current date.
3. Manage subsystem sprawl: move domain descriptions exceeding 30 lines into `.agents/references/<domain>.md` and leave context pointers in `CODEBASE.md`. Update `GLOSSARY.md` with core entity definitions.

Completion criterion. `CODEBASE.md` written to disk with updated staleness date, delimited blocks, and total line count within 250 lines.

### Step 6. Verification, diff audit, and gate testing

Audit generated files against technical standards, backup diffs, and negative test cases before concluding:
1. Run deterministic line count validation:
   ```bash
   wc -l AGENTS.md CODEBASE.md
   ```
   Confirm `AGENTS.md` is 150 or fewer lines, and `CODEBASE.md` is 250 or fewer lines.
2. Run formatting and style audit covering zero em dashes, zero en dashes, colons only before lists or code blocks, and zero banned vocabulary words.
3. In Mode 2, generate `diff -u` against each Step 3 `.bak` file (`diff -u <backup> <live> > .agents/state/upsert-codebase-docs/<file>.diff; rc=$?; test "$rc" -le 1`) and verify line-budget compression did not silently drop custom rules, relocation lists, or mode caveats.
4. Verify all documented paths, scripts, and gate commands exist on disk. Whenever documentation introduces or modifies a verification gate script or multi-branch shell check, test both a passing run and a synthetic failing input (`exit != 0` with zero `|| true` swallowing main exits) and execute every conditional branch at least once (using synthetic logs if live runs skip a branch).

Completion criterion. Line budgets exit `0`, `.agents/state/upsert-codebase-docs/verification.txt` records `wc -l`, Mode 2 `diff -u` inspection confirms zero unintended rule loss, and every documented gate script passes both passing and synthetic fail/branch checks.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
|---|---|---|---|---|
| UCD-1 | Bloated AGENTS.md | Allows AGENTS.md to sprawl past 150 lines | Context budget exhaustion on every agent session | Cap at 150 lines; delegate detail to `CODEBASE.md` |
| UCD-2 | Transient docs | Documents sprint tasks or temporary bug workarounds | Docs rot the moment the task is completed | Document only stable architecture and persistent patterns |
| UCD-3 | Rotting links | Uses relative links to files that get relocated | Breaks context navigation pointers on future sessions | Use root-relative paths and verify with `test -f` |
| UCD-4 | README cloning | Duplicates human marketing copy into AGENTS.md | Dilutes machine-executable signal with promotional fluff | Keep AGENTS.md focused strictly on commands and rules |
| UCD-5 | Silent overwrite | Replaces AGENTS.md without taking a backup or diff | Erases hard-won custom developer rules and invariants | Create timestamped backup and obtain user confirmation |
| UCD-6 | Codebase mutation | Modifies application source code during doc updates | Leaks documentation updates into functional systems | Restrict file modifications strictly to doc paths |
| UCD-7 | Stale claim propagation | Summarizes or copies behavioral claims from old docs without checking source symbols | Repeats false architecture myths (such as non-existent zero-thread or ring-buffer models) across sessions | Run the Step 2 contradiction audit against live symbols in `src/` before drafting |
| UCD-8 | Compression rule loss | Trims `AGENTS.md` or `.agents/references/` to meet line ceilings without diffing against backups | Silently drops load-bearing invariants or relocation tables | Run `diff -u` against Step 3 `.bak` files in Step 6 and restore dropped rules via `.agents/references/` |

## Boundary isolation

Confine updates strictly to documentation files (`AGENTS.md`, `CODEBASE.md`, `GLOSSARY.md`). Never modify project source code, configuration files, or database migrations while updating documentation.

## Quick audit checklist

| Check | Passing condition |
|---|---|
| Contradiction audit | Every behavioral claim from old docs checked against live source symbols in `contradiction-audit.md` |
| User alignment gate | Findings and target files presented to user and approved before editing files |
| Backup protection | Timestamped backups created in `.agents/state/` before modifying existing files |
| Post-edit diff guard | `diff -u` against Step 3 `.bak` confirms zero custom rules or caveats dropped |
| Gate negative and branch tests | Documented verification commands reject synthetic failures (zero `\|\| true` masking) and cover all branches |
| Line budget | `AGENTS.md` <= 150 lines, `CODEBASE.md` <= 250 lines verified with `wc -l` |
| Progressive disclosure | Subsystems exceeding 30 lines placed in `.agents/references/` |
| Domain terminology | Core entities mapped to `GLOSSARY.md` to prevent synonym cycling |
| Delimiters | Auto-generated sections in `CODEBASE.md` wrapped in HTML comment bounds |
| Anti-patterns | Anti-pattern table adheres to 5-column schema with stable IDs |
| Style and punctuation | Zero em dashes, zero mid-sentence colons, sentence case headings |
| Concrete rules | Every negative constraint paired with an immediate positive action |
| Truth grounding | All paths, commands, and pointers match repository reality |
