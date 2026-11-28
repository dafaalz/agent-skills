---
name: writing-plans
description: "Use when creating phased implementation plans with test-first tasks from a design specification before writing code. Don't use for initial design ideation (use brainstorming), exploratory research (use recursive-research), direct code execution (use executing-plans), or multi-task plan verification and audit defense (use agent-planning)."
---

# Writing implementation plans

Turn validated design specifications into phased implementation plans before writing code. Every task produces working, testable software with exact file targets, behavioral test assertions, interface contracts, and deterministic verification commands.

Assume the implementer has no prior context of the codebase and needs explicit file paths, signatures, and test commands for every step.

<HARD-GATE>
Write-Target Boundary. Write only to `$WPL_RUN_DIR` (defaulting to `.agents/state/writing-plans/$WPL_RUN_ID`) and `docs/plans/` (or a single user-specified plan path). Never modify application source, tests, schemas, or build configs while drafting or reviewing a plan, and never delete plans or design specs from this skill.
</HARD-GATE>

Save plans to `docs/plans/YYYY-MM-DD-<feature-name>.md` as transient scaffolding unless the user specifies another path. Plan cleanup happens in `executing-plans` only after final verification.

## Modes

Declare the operating mode before Step 1:
- **Author mode (default).** Run Steps 1 through 4 to map target files, draft test-first tasks into `docs/plans/YYYY-MM-DD-<feature-name>.md`, review the plan in an isolated context, and present execution choices.
- **Review mode.** Run Steps 1 and 3 only against an existing plan file, writing findings to `$WPL_RUN_DIR/audit.md` without rewriting or purging the plan.

## Reference quick routing

| Target scope | Reference module | Load trigger |
| --- | --- | --- |
| Plan document review prompt | [references/plan-document-reviewer-prompt.md](references/plan-document-reviewer-prompt.md) | Load in Step 3 when dispatching a zero-history plan reviewer |

## Boundary isolation

Writing plans emits execution scaffolding (`docs/plans/`) and run state (`$WPL_RUN_DIR`) exclusively. Never edit production source files, test suites, database schemas, or lockfiles while planning.

Precedence. This skill owns task decomposition and plan structure; `agent-planning` owns sealed empirical evidence and formal amendments; `executing-plans` owns execution and post-verification purge.

## Workflow

Bind run-scoped state paths once before Step 1 and keep the same `WPL_RUN_ID` across all steps:

```zsh
WPL_RUN_ID="${WPL_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
WPL_RUN_DIR="${WPL_RUN_DIR:-.agents/state/writing-plans/$WPL_RUN_ID}"
mkdir -p "$WPL_RUN_DIR" "docs/plans"
```

### Step 1. Scope audit and file mapping

Inspect the source specification and repository layout before defining tasks:

1. Verify subsystem boundaries; if the spec spans independent subsystems, split them into separate plan files and design the first one completely before starting the rest.
2. Map every file to create, modify, or split, keeping single-responsibility boundaries and co-locating files that change together.
3. Follow established repository naming, directory, and module patterns, planning splits when an existing target file is already oversized.
4. Write the target inventory to `$WPL_RUN_DIR/file-map.json`.

Completion criterion. `"$WPL_RUN_DIR/file-map.json"` exists on disk listing every target file, responsibility, and subsystem.

### Step 2. Task decomposition and plan drafting

Draft `docs/plans/YYYY-MM-DD-<feature-name>.md` in `Author` mode using `## Reference templates and rules` below:

1. Open with the mandatory plan header, copying `Source spec` verbatim from `brainstorming` (`source_spec` / `$BRA_SPEC_PATH`) or writing `none`.
2. Partition work into bite-sized tasks where each task touches at most 2 production files and 1 test file.
3. Sequence a thin end-to-end tracer-bullet vertical slice first to prove integration before expanding edge cases.
4. Declare explicit task blocking dependencies (`Depends on: Task X`) forming a clean DAG so `executing-plans` can parallelize independent ready-frontier tasks.
5. Enforce red-green TDD ordering per task (`write failing test -> run failing test -> write minimal implementation -> run passing test -> commit`) with exact file paths, exported signatures, assertion contracts, and deterministic verification commands.

Completion criterion. `docs/plans/YYYY-MM-DD-<feature-name>.md` exists on disk with the mandatory header, `Source spec` field, test-first tasks, exact target paths, and verification commands.

### Step 3. Isolated adversarial plan review

Audit the plan against the source specification before presenting it to the user:

1. Check every specification section against explicit tasks and verify signature, parameter, and type consistency across tasks.
2. Scan for placeholders with `grep -Enw 'TODO|TBD|FIXME' "$WPL_PLAN_PATH"` and resolve every hit.
3. Dispatch `references/plan-document-reviewer-prompt.md` against `$WPL_PLAN_PATH` in a zero-history isolated context (in T3 Code via `create_threads` -> `t3_thread_wait` -> `t3_thread_read`; in other harnesses via a fresh subagent with zero inherited author transcript) and fix every reported blocker.
4. Record the review result in `$WPL_RUN_DIR/audit.md`.

Completion criterion. `! grep -Enw 'TODO|TBD|FIXME' "$WPL_PLAN_PATH"` exits with status `0` and `"$WPL_RUN_DIR/audit.md"` exists on disk recording reviewer sign-off with zero unresolved defects.

### Step 4. Execution handoff

Present the saved plan path and halt for execution mode choice:

1. State the exact plan path under `docs/plans/`.
2. Offer Mode 2 Subagent Delegation (recommended for independent multi-task DAGs) or Mode 1 Inline Batch Execution under `executing-plans`.
3. Wait for explicit user confirmation before executing any implementation task.

Completion criterion. The plan path exists on disk and execution options are presented to the user with zero code mutations performed.

## Reference templates and rules

### Plan document header template

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers.** Execute this plan with `executing-plans` using Mode 2 subagent delegation or Mode 1 inline batches. Track task progress with `[x]` checkboxes.

**Goal.** [One sentence stating what this builds]

**Architecture.** [2 to 3 sentences stating module boundaries and data flow]

**Tech stack.** [Verified runtime, libraries, and test runner]

**Source spec.** <exact-spec-path-or-none>

---
```

### Task structure template

````markdown
### Task N. [Component name]

**Dependencies.** Depends on Task 1. Blocks Task 3.

**Files**
- Create `exact/path/to/module.ext`
- Modify `exact/path/to/caller.ext:10-40`
- Test `tests/exact/path/to/module.test.ext`

- [ ] **Step 1. Write failing test.** Specify assertions, edge inputs, and expected failure mode.
- [ ] **Step 2. Verify red run.** Run `<exact test command>` and confirm expected assertion failure.
- [ ] **Step 3. Write minimal implementation.** Define exact exported signatures, error contracts, and caller edits without guessing compiler internals.
- [ ] **Step 4. Verify green run.** Run `<exact test command>` and confirm exit code `0`.
- [ ] **Step 5. Commit task.** Stage only declared task files with `git add` and commit atomically.
````

### Precision and goal-driven standards

* Specify exact file paths, exported symbols, parameter/return types, and error types rather than speculative full implementation blocks.
* Convert vague steps (`"add input validation"`) into testable gates (`"write tests asserting 422 on invalid inputs, verify failure, implement schema check, verify exit 0"`).
* Keep every command runnable verbatim in the target shell with explicit expected exit status or failure condition.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| WPA-1 | Phantom execution skill | Names a nonexistent skill directory in handoff | Handoff fails at skill discovery | Cite `executing-plans` and verify sibling paths exist |
| WPA-2 | Unanchored task map | Finishes Step 1 with no file on disk | Subsequent sessions lose subsystem mapping | Persist the map to `$WPL_RUN_DIR/file-map.json` |
| WPA-3 | Clock-based granularity | Bounds task size in minutes no tool measures | Agents slice tasks inconsistently | Bound each task to at most 2 production files and 1 test file |
| WPA-4 | Unverified review claim | Marks audit passed while skipping isolated review | Defects survive into code implementation | Run `references/plan-document-reviewer-prompt.md` in zero-history context |
| WPA-5 | Narration preamble | Announces the skill in chat before drafting | Wastes context without advancing planning | Start directly on Step 1 scope mapping |

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Header structure | Mandatory header present with goal, architecture, tech stack, and verbatim `Source spec` |
| Task granularity | Each task touches at most 2 production files and 1 test file with red-green TDD steps |
| Dependency graph | Every task declares explicit blocking dependencies (`Depends on`) and tracer-bullet order |
| Verification commands | Exact test commands and expected exit codes recorded per task |
| Zero placeholders | `! grep -Enw 'TODO|TBD|FIXME'` exits `0`; reviewer sign-off written to `$WPL_RUN_DIR/audit.md` |
| Path isolation | Transient plans saved under `docs/plans/` and run state isolated under `$WPL_RUN_DIR` |
