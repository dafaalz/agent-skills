---
name: code-review
description: Use when reviewing code changes, standalone scripts, or isolated functions, evaluating review feedback, pushing back on incorrect suggestions, or verifying review fixes. Don't use for security vulnerability or exploitability audits (use security-audit), automated test suites (use testing-patterns), or lint fixing (run the project linter directly).
---

# Code review

Unify requesting and receiving code review into one evidence-driven workflow that isolates Standards from Spec, applies adversarial falsification, and verifies every suggestion against codebase truth.

<HARD-GATE>
Write-Target Boundary. Declare `CR_RUN_ID` before Step 1 and write review artifacts exclusively under `$CR_RUN_DIR` (defaulting to `.agents/state/code-review/$CR_RUN_ID`). In Request mode, never modify tracked repository files. In Feedback mode, edit only files inside the reviewed commit range; never refactor unreviewed logic, run `git reset --hard`, `git rebase -i`, or `git push --force`, or touch `conventional-commit` and `pull-request` state targets.
</HARD-GATE>

## Modes

Declare one operating mode before Step 1 without interleaving Request and Feedback phases:
- **Request mode (default).** Run Steps 1 through 4 to dispatch isolated Standards and Spec reviewers and emit `$CR_RUN_DIR/review.md`.
- **Feedback mode.** Run Steps 5 and 6 only, reading `$CR_REVIEW_PATH` (defaulting to `$CR_RUN_DIR/review.md` when present) and emitting `$CR_RUN_DIR/feedback-response.md`.
- **End-to-end mode.** Run Steps 1 through 6 sequentially.
- **Standalone snippet mode.** For pasted code outside git, skip commit extraction in Step 1, run the Adversarial falsification protocol directly, and surface requirement contradictions before proposing fixes.

## Reference quick routing

| Review domain | Reference module | Load trigger |
|---|---|---|
| Architectural lenses and smells | [references/architectural-lenses.md](references/architectural-lenses.md) | Load in Step 2 and Step 3 as the baseline Standards rubric and Fowler smell catalog |
| Subagent reviewer templates | [references/code-reviewer-prompt.md](references/code-reviewer-prompt.md) | Always load in Step 3 before dispatching isolated Standards and Spec subagents |
| Comment hygiene | [references/comment-hygiene.md](references/comment-hygiene.md) | Load when auditing noisy AI comments while preserving business-context comments |
| Feedback and pushback protocol | [references/feedback-protocol.md](references/feedback-protocol.md) | Always load in Step 5 for banned performative agreement, YAGNI checks, and pushback |

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `CR_RUN_ID` across all steps:

```zsh
CR_RUN_ID="${CR_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
CR_RUN_DIR="${CR_RUN_DIR:-.agents/state/code-review/$CR_RUN_ID}"
CR_REVIEW_PATH="${CR_REVIEW_PATH:-$CR_RUN_DIR/review.md}"
mkdir -p "$CR_RUN_DIR"
```

### Step 1. Commit boundary extraction and pre-flight validation

Resolve `FIXED_POINT` (commit SHA, branch, tag, or merge base; prompt if unspecified) and confirm the target diff is non-empty:

```zsh
git rev-parse --verify "${FIXED_POINT}" && \
BASE_SHA=$(git merge-base "${FIXED_POINT}" HEAD) && \
HEAD_SHA=$(git rev-parse HEAD) && \
git diff --stat "${BASE_SHA}...${HEAD_SHA}" | tee "$CR_RUN_DIR/diff-stat.txt"
```

Halt immediately if `git rev-parse` fails or `$CR_RUN_DIR/diff-stat.txt` is empty.

Completion criterion. `test -s "$CR_RUN_DIR/diff-stat.txt"` exits with status `0` and resolved `BASE_SHA` plus `HEAD_SHA` are recorded in `$CR_RUN_DIR/diff-stat.txt`.

### Step 2. Spec and standards discovery

Locate inputs for both axes before dispatch:

1. **Spec sources (priority order).** Commit issue refs (`#123`, `Closes #45`, `!67`), explicit user path or URL, or matching files under `docs/` or `specs/`. Ask if absent; mark `spec: skipped` if unavailable.
2. **Standards sources.** Repository guides (`AGENTS.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`) overriding baseline Fowler smells in `references/architectural-lenses.md`.

Record resolved paths in `$CR_RUN_DIR/inputs.json`.

Completion criterion. `$CR_RUN_DIR/inputs.json` exists on disk listing resolved standards paths and either a spec source or `"spec": "skipped"`.

### Step 3. Two-axis parallel reviewer dispatch

Dispatch Standards and Spec reviewers concurrently in fresh zero-history subagents (in T3 Code via `create_threads` -> `t3_thread_wait` -> `t3_thread_read`; otherwise fresh isolated subagents) using `references/code-reviewer-prompt.md`. Pass the envelopes verbatim without paraphrasing (skip Spec dispatch if marked unavailable):

```yaml
# STANDARDS ENVELOPE (VERBATIM)
axis: standards
diff_command: "git diff BASE_SHA...HEAD_SHA"
commit_log_command: "git log BASE_SHA..HEAD --oneline"
base_sha: "<sha>"
head_sha: "<sha>"
standard_files: ["<explicit path>"]
smell_reference: "skills/code-review/references/architectural-lenses.md#section-3"
required_output_schema: ["id", "tier", "file", "line", "finding", "suggested_fix"]
word_budget: 400
```

```yaml
# SPEC ENVELOPE (VERBATIM)
axis: spec
diff_command: "git diff BASE_SHA...HEAD_SHA"
spec_source: "<explicit path or URL or 'unavailable'>"
required_output_schema: ["id", "tier", "file", "line", "spec_quote", "finding", "suggested_fix"]
word_budget: 400
```

Completion criterion. Raw isolated subagent outputs for all active axes are saved under `$CR_RUN_DIR/axis-outputs.md` within the 400-word per-axis budget.

### Step 4. Independent axis aggregation and adversarial triage

Aggregate `$CR_RUN_DIR/axis-outputs.md` into `$CR_RUN_DIR/review.md` under separate `## Standards` and `## Spec` headings without cross-ranking axes (omit `## Spec` with an explicit `spec: skipped` line only when Step 2 marked it unavailable). Format every row as `ID | Tier (Critical|Important|Minor) | File | Line | Finding | Suggested fix` and close with a single count line per axis.

Apply the **Adversarial falsification protocol** on high-stakes logic, permissions, migrations, and shared utilities before finalizing:

* Formulate explicit disproof hypotheses and grep all downstream callers for contract breakage.
* Trace error paths (`CR-9`, `CR-11`) so deletes and batch loops never hide upstream failures or return false-success exit codes.
* Verify dry-run isolation (`CR-10`), space-safe and BSD/GNU-safe input handling (`CR-12`), and concurrency (`mktemp`), `noexcept`/OOM, `sz=0`, branch coverage, and disk-verified `file.ext:line` citations (`CR-13`, or run `"${WAP_SKILL_DIR:-skills/web-advisor-prompt}/scripts/audit_response.py"` on saved critiques).
* Self-audit your own proposed revisions under the same checks before emitting them.

Completion criterion. `$CR_RUN_DIR/review.md` exists on disk with `## Standards` (and `## Spec` or `spec: skipped`), valid 6-column finding rows, and verified `file.ext:line` citations.

### Step 5. Feedback verification and pushback loop (`Feedback` / `End-to-end`)

Follow `references/feedback-protocol.md` for every review comment (read, restate, verify against code and tests, evaluate fit, respond factually without praise, queue approved edits). Hold implementation until all ambiguous items are clarified.

Completion criterion. `$CR_RUN_DIR/feedback-response.md` exists on disk mapping every review item to verified codebase evidence, factual pushback, or queued remediation.

### Step 6. Surgical remediation and regression pass (`Feedback` / `End-to-end`)

Apply accepted fixes one item at a time inside the reviewed commit range (clarifications first, critical bugs second, grep all callers before shared edits, localized fixes third, structural changes last; mark intentional bounds with `shortcut: <limit>, <when to upgrade>`). Run targeted tests after each edit, then execute the full test suite and linters, saving verification logs to `$CR_RUN_DIR/remediation-verification.txt`.

Completion criterion. `$CR_RUN_DIR/remediation-verification.txt` exists on disk recording exit code `0` for per-fix targeted tests, full test suite, and project linters.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| CR-1 | Performative agreement | Replies with "Great catch!" or praise instead of verified facts | Masks whether the suggestion was checked against code | State verified file path, line, and test result directly |
| CR-2 | Blind implementation | Applies reviewer advice without checking callers or tests | Breaks invariants outside the reviewer's view | Verify every item in Step 5 against code and tests first |
| CR-3 | Fix batching | Edits all findings at once and tests only at the end | Compounds regressions and hides causal failures | Apply one fix at a time with targeted test runs |
| CR-4 | Unverified claim of fix | Declares fixes complete without running targeted tests | Ships broken code under false confidence | Run `verification-before-completion` after fixes |
| CR-5 | Pushback without facts | Rejects feedback based on personal preference | Erodes trust and leaves real defects open | Cite tests, specs, benchmarks, or concrete invariants |
| CR-6 | Skipped clarification | Implements partial items while sibling comments stay ambiguous | Later clarifications invalidate earlier edits | Resolve every ambiguous comment before editing code |
| CR-7 | Speculative abstraction | Adds unused flags or exports with zero callers | Violates YAGNI and inflates maintenance surface | Grep call sites first and reject zero-caller additions |
| CR-8 | Happy-path review | Reviews high-stakes diffs without disproof hypotheses | Lets boundary, auth, and migration bugs ship | Run the Adversarial falsification protocol in Step 4 |
| CR-9 | Destructive error swallowing | Uses blanket suppression (`OR-true` fallback or bare `except`) before deletes or writes | Executes destructive steps after silent I/O failures | Isolate only expected non-fatal codes (`grep` 1) and abort on others |
| CR-10 | Dry-run side-effect leak | Guards final delete while leaving writes or appends unguarded | Mutates state during read-only preview runs | Wrap every mutating call inside the dry-run guard |
| CR-11 | False-success exit status | Logs loop errors and returns `0` or `True` at the end | Masks partial batch failures from CI and callers | Track failure flags across loops and exit non-zero |
| CR-12 | Unsafe input and dialect | Leaves vars unquoted or uses GNU flags (`grep -P`, `sed -i`) on BSD | Breaks on spaces and crashes on macOS userland | Quote variables, use `-print0`, and match host userland |
| CR-13 | Concurrency, OOM, and citation blindness | Ignores `/tmp` races, `noexcept` allocations, `sz=0`, or unverified lines | Causes race corruption, `std::terminate`, or phantom citations | Use `mktemp`, check OOM and `sz=0`, verify every `file:line` |

## Boundary isolation

Keep Request mode strictly read-only outside `$CR_RUN_DIR`. Confine Feedback edits strictly to files in the reviewed commit range, leaving `conventional-commit` and `pull-request` state targets untouched.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Diff and inputs | `$CR_RUN_DIR/diff-stat.txt` non-empty and `$CR_RUN_DIR/inputs.json` resolved |
| Axis isolation | Standards and Spec dispatched in zero-history subagents and aggregated separately |
| Adversarial depth | Disproof hypotheses, error paths (`CR-9` to `CR-13`), and `file.ext:line` verified |
| Feedback rigor | `$CR_RUN_DIR/feedback-response.md` contains zero performative praise and verified pushback |
| Surgical verification | One-by-one fixes pass targeted and full suite runs in `$CR_RUN_DIR/remediation-verification.txt` |
