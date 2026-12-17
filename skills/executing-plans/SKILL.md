---
name: executing-plans
description: "Use when executing written implementation plans batch by batch inline in the current session or task by task via delegated subagents. Don't use for architectural design (use codebase-design), plan authoring (use writing-plans), open-ended ideation (use brainstorming), or multi-task plan verification and audit defense (use agent-planning)."
---

# Executing implementation plans

Execute implementation plans under `docs/plans/` (or an explicit user-supplied plan path) via inline batch execution or isolated subagent delegation while preserving TDD discipline, strict write boundaries, and verified git state.

<HARD-GATE>
Write-Target Boundary. Write only to paths declared in the active task `Files` block, the active plan file for `- [x]` checkbox updates, and `$EXP_RUN_DIR` (defaulting to `.agents/state/executing-plans/$EXP_RUN_ID`) for receipts and blockers. Never run `git commit --amend`, `git reset --hard`, `git push --force`, or any destructive command without explicit user approval; prefer fresh commits or stop and escalate blockers. Mode 1 and Mode 2 both obey this gate.
</HARD-GATE>

## Modes

Choose an execution mode before Pre-execution verification:

| Dimension | Mode 1 (Inline batch execution) | Mode 2 (Subagent delegation) |
| --- | --- | --- |
| Context isolation | Current session context | Fresh zero-history subagent per task |
| Best suited for | 1 to 3 tightly coupled tasks | 4+ modular or DAG-parallelizable tasks |
| Review gate | User checkpoint after each batch | Two-stage isolated review (spec compliance, then code quality) |

When unspecified, default to Mode 1 for 1 to 3 tightly coupled tasks and Mode 2 for 4 or more independent tasks; ask the user when coupling vs parallelism trade-offs are ambiguous.

## Reference quick routing

| Target scope | Reference or prompt file | Load trigger |
| --- | --- | --- |
| Domain-to-skill ingestion map | [references/subagent-skill-loading.md](references/subagent-skill-loading.md) | Load in Mode 2 Step 2 to wire domain skills into implementer envelopes |
| Concurrent task partitioning | [references/parallel-dispatch.md](references/parallel-dispatch.md) | Load when running independent DAG frontier tasks in parallel |
| Implementer task prompt | [prompts/implementer-prompt.md](prompts/implementer-prompt.md) | Load in Mode 2 Step 2 when dispatching a task implementer |
| Spec compliance reviewer | [prompts/spec-reviewer-prompt.md](prompts/spec-reviewer-prompt.md) | Load in Mode 2 Step 3 for independent requirement diff audit |
| Code quality reviewer | [prompts/code-quality-reviewer-prompt.md](prompts/code-quality-reviewer-prompt.md) | Load in Mode 2 Step 3 after spec compliance passes |

## Pre-execution verification

Bind run-scoped state variables once before editing code under either mode:

```zsh
EXP_RUN_ID="${EXP_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
EXP_RUN_DIR="${EXP_RUN_DIR:-.agents/state/executing-plans/$EXP_RUN_ID}"
mkdir -p "$EXP_RUN_DIR"
```

Complete these five baseline checks before Task 1:

1. Verify branch safety via `git rev-parse --abbrev-ref HEAD`; stay off `main` or `master` except during single-branch repository maintenance on `skills/` or `.agents/`.
2. Inspect plan completeness and confirm zero placeholders (`TODO`, `TBD`, `FIXME`) remain.
3. Run the existing test suite once. On baseline failure, write failing command and output to `$EXP_RUN_DIR/baseline-failures.md` and ask the user whether to fix baseline first or abort.
4. Confirm clean git status via `git status --porcelain`; commit or stash unrelated edits before starting.
5. Prioritize live compiler, linter, and test diagnostics over outdated example snippets inside plan markdown.

Completion criterion. Git status is clean on the intended branch and baseline test suites exit with status `0` (or user approval is recorded after `$EXP_RUN_DIR/baseline-failures.md`).

## Mode 1. Inline batch execution

### Step 1. Define batch boundaries

Partition plan tasks into sequential batches of 1 to 3 tightly coupled tasks and announce the active batch boundary.

Completion criterion. Active batch task IDs and dependency bounds are fixed before editing files.

### Step 2. Test-driven task execution

Execute each task in red-green order:

1. Run the planned test command and confirm it fails on missing behavior rather than broken imports.
2. Write minimal implementation code favoring existing repo helpers first, standard library second, installed dependencies third, and minimal new code last.
3. Re-run the test command and verify exit code `0`.
4. Clean orphan symbols from your own edits, update `- [ ]` to `- [x]` in the plan file, and commit staged task files atomically (`git add <files> && git commit -m "..."`).

Completion criterion. All batch tasks pass red-green test runs, mark `- [x]` in the plan file, and have atomic git commits.

### Step 3. Batch review checkpoint

Run regression tests across affected callers, inspect `git diff --stat <base-sha>..HEAD`, report test outputs and commit hashes, and pause for explicit user confirmation before starting the next batch.

Completion criterion. Regression tests exit `0` and explicit user confirmation is received before the next batch starts.

## Mode 2. Subagent delegation

### Step 1. Plan parsing and ready-frontier queue

Read the plan file under `docs/plans/` (or user-supplied path), extract task specs, declared `Files` allowlists, blocking dependencies, and verification commands into memory while keeping the plan file as single source of truth.

Completion criterion. Full task DAG, write allowlists, and test commands are parsed from the plan file.

### Step 2. Dispatch implementer with zero-paraphrase envelope

Never paraphrase task requirements. Pass immutable file pointers and task IDs inside this envelope alongside `prompts/implementer-prompt.md` and skill mappings from `references/subagent-skill-loading.md`:

```yaml
# SUBAGENT INVARIANT ENVELOPE (DO NOT MODIFY)
task_source_file: docs/plans/<slug>-plan.md
task_id: "Phase X, Task Y"
workspace_runtime:
  package_manager: "<pm>"
  test_runner: "<test-runner-cmd>"
required_skills_to_load: ["skills/<domain>/SKILL.md"]
write_allowlist: ["<target-file-1>", "<target-file-2>"]
prohibited_actions:
  rule_1: "Do not modify files outside write_allowlist."
  rule_2: "Do not alter package manifests or lockfiles unless specified."
  rule_3: "Do not skip exact verification commands."
```

Follow `references/parallel-dispatch.md` when dispatching non-overlapping frontier tasks concurrently. Require opening-turn confirmation of ingested skills and a raw receipt citing mutated files, test command, exit code, and output tail.

Completion criterion. Implementer finishes and returns a raw command receipt with exit code `0`.

### Step 3. Boundary validation and two-stage isolated review

Verify every subagent result independently before accepting it:

1. Run `git status --porcelain` and `git diff --name-only`. Halt immediately if any edited file sits outside `write_allowlist` (restore uncommitted stray edits via `git restore --source=HEAD --staged --worktree -- <file>`, or record commit SHA and ask user before rewriting history).
2. Dispatch a fresh zero-history Spec Compliance Reviewer (`prompts/spec-reviewer-prompt.md`) checking actual git diffs line by line against plan requirements.
3. After spec compliance passes, dispatch a fresh zero-history Code Quality Reviewer (`prompts/code-quality-reviewer-prompt.md`, delegating code-review templates in `skills/code-review/references/`).
4. Cap review loops at 3 cycles per task. On cycle 3 failure, stop, write `$EXP_RUN_DIR/execution-blocker.json` (`task_id`, `failed_review`, `diff_sha`, `reviewer_output`), and escalate to the user.

Completion criterion. Git diff stays strictly inside `write_allowlist`, review cycles remain `<= 3`, and both independent reviewers pass.

### Step 4. Mark completed and advance

Update the task checkbox to `- [x]`, proceed along the DAG, and verify branch diff totals once all tasks finish (`BASE_REF=$(git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null || printf 'main'); BASE_SHA=$(git merge-base "$BASE_REF" HEAD); git diff --stat "${BASE_SHA}..HEAD"`).

Completion criterion. Plan checkboxes reflect `[x]` for completed tasks and cumulative diff stats are verified cleanly.

## Integration and completion handoff

Coordinate with `writing-plans` (plan creation), `code-review` (review templates), `testing-patterns` / `codebase-design` / `frontend-design` / `ui-motion` / `security-audit` (domain constraints), and `verification-before-completion` (final gate).

After all plan tasks pass:

1. Verify every task checkbox shows `- [x]` and run the full test suite cleanly.
2. Write `$EXP_RUN_DIR/execution-receipt.json` capturing commit SHAs, test command, and exit code `0`.
3. Inspect the plan header `Source spec` field; only if its referenced file header declares `artifact_type: component-spec` should `component_spec_path_abs` be queued for purge (never infer spec paths from plan names, and never purge `adr` specs).
4. Derive `plan_path_rel` from `git ls-files --full-name -- "$plan_path_abs"`; record `"not-recoverable"` (`plan_tracked: false`) when untracked, or `git show <plan_last_commit_sha>:<plan_path_rel>` when tracked (repeating for any eligible component spec).
5. Present `plan_recovery_command` to the user. Only on explicit confirmation, run `rm -f -- "$plan_path_abs"` (and `"$component_spec_path_abs"` if applicable) and record `plan_cleanup: "confirmed"` (otherwise `"user-declined"`).
6. Transition to `verification-before-completion` before claiming branch completion or opening a PR.

Completion criterion. Full test suite exits `0`, `$EXP_RUN_DIR/execution-receipt.json` records verified provenance and cleanup status, and handoff enters `verification-before-completion`.

## Boundary isolation

Execute changes strictly within plan `write_allowlist` paths, `- [x]` checkbox updates, and `$EXP_RUN_DIR`. Keep source code, schemas, commit messages, and commands free of persona artifacts.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| EXP-1 | Skipped baseline red check | Starts tasks on an already failing suite without halting | New regressions blend into pre-existing failures | Record failures to `$EXP_RUN_DIR/baseline-failures.md` and ask user before proceeding |
| EXP-2 | Allowlist scope bleed | Accepts subagent edits outside declared `write_allowlist` | Parallel or eager agents corrupt adjacent modules | Diff against `write_allowlist` in Step 3 before reviewing |
| EXP-3 | Unverified self-report | Skips independent spec or code quality review when subagent reports DONE | Subtle spec omissions ship without inspection | Dispatch fresh zero-history reviewers via `prompts/` |
| EXP-4 | Speculative ADR purge | Infers spec filenames or deletes `artifact_type: adr` documents | Destroys permanent architectural decision records | Purge only paths explicitly declaring `artifact_type: component-spec` |
| EXP-5 | Narration preamble | Opens turn with `"I am using the executing-plans skill..."` | Emits zero-value boilerplate violating `unslop` | Open directly with Pre-execution verification checks |
| EXP-6 | Assumed cross-file contract in parallel fan-out | Dispatches concurrent subagents on disjoint files without grepping exact live signatures, signal arities, or macro-generated accessors on disk | Parallel edits compile in isolation but collide or fail type-checking during workspace integration | Grep and quote verbatim shared signatures, arities, and macro-generated symbols from disk into every sibling subagent envelope before dispatch, and run a unified workspace build after fan-in |
| EXP-7 | Blind re-delegation without primary audit | Dispatches broad parallel subagent waves after a user quality or accuracy complaint without first inspecting live integration seams, runtime headroom, and primary domain references directly | Subagents polish isolated files while cross-module defects, wrong domain assumptions, and resource bottlenecks persist across waves | Inspect live integration seams, host disk or runtime budgets, and primary references yourself before scoping the next wave, then brief each worker on concrete verified defects rather than vague polish goals |

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Write boundary | Only plan `write_allowlist`, checkbox state, and `$EXP_RUN_DIR` modified |
| Branch and baseline | Feature branch active (or maintenance exception) and baseline suite verified before Task 1 |
| Invariant dispatch | Mode 2 passes verbatim file pointers, domain skill refs, and `write_allowlist` |
| Boundary diff check | `git diff --name-only` matches task `write_allowlist` cleanly |
| Two-stage review | Independent Spec Compliance and Code Quality reviews pass within 3 cycles |
| Safe purge and handoff | Recovery command logged, purge confirmed by user, final checks handed to `verification-before-completion` |
