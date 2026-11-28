---
name: agent-planning
description: Use when authoring multi-task execution plans, defining acceptance criteria across multiple files or repos, verifying plan evidence before submission, or responding to audit feedback. Don't use for single-task drafting (use writing-plans), batch execution (use executing-plans), external model prompting (use web-advisor-prompt), UI styling (use frontend-design), or UX critique (use ui-ux-review).
---

# Agent planning and empirical verification

Govern authoring, empirical evidence sealing, and audit-response amendments for multi-task execution plans across multiple files or repositories.

<HARD-GATE>
Write-Target Boundary. Declare `APL_RUN_ID` before Step 1 and write audit artifacts exclusively under `$APL_RUN_DIR` (defaulting to `.agents/state/agent-planning/$APL_RUN_ID`) plus the declared plan file. Never edit application source code, tests, database schemas, or config files during planning or verification. Any mutation outside these paths requires an explicit user-approved amendment with a recorded rollback command.
</HARD-GATE>

## Modes

Declare one operating mode before Step 1 (`writing-plans` owns task content and plan layout; this skill owns empirical evidence sealing and audit responses):
- **Author mode (default).** Draft a new multi-task plan across Steps 1 through 4.
- **Verification mode.** Audit an existing plan read-only across Step 1, Step 2, and Step 4 (skip Step 3 because verification emits no new plan artifacts).
- **Audit-response mode.** Amend a sealed plan strictly via the amendment ceremony across Steps 1 through 4.

## Reference quick routing

| Topic or phase | Reference module | Load trigger |
|---|---|---|
| Authoring discipline and invariants | [references/plan-authoring-discipline.md](references/plan-authoring-discipline.md) | Load in Author mode for task boundaries, rate-limit budgets, and verification contracts |
| Pre-submission readiness checklist | [references/plan-readiness-checklist.md](references/plan-readiness-checklist.md) | Load in Step 4 before requesting submission sign-off |
| Audit feedback and blocker response | [references/audit-response-discipline.md](references/audit-response-discipline.md) | Load in Audit-response mode when amending sealed plans or clearing blockers |
| Auditor and evaluator discipline | [references/auditor-and-evaluator-discipline.md](references/auditor-and-evaluator-discipline.md) | Load in Verification mode to validate auditor commands against target environments |

## Core principles

1. **Empirical primacy.** Never predict command outcomes; run every verification command and attach raw stdout.
2. **Ground-truth boundaries.** Inspect exact file boundaries with `sed -n` before committing line-slice commands to a plan.
3. **Sealed state invariance.** Treat formally verified and sealed tasks as immutable unless reopened via explicit amendment.
4. **Bidirectional accountability.** Verify auditor and evaluator commands against the declared host OS and shell dialect.

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `APL_RUN_ID` across all steps:

```zsh
APL_RUN_ID="${APL_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
APL_RUN_DIR="${APL_RUN_DIR:-.agents/state/agent-planning/$APL_RUN_ID}"
mkdir -p "$APL_RUN_DIR/plan-evidence"
```

### Step 1. Intake and target map

Record the declared plan path, every target file path, binary acceptance criteria, and exact rollback commands in `$APL_RUN_DIR/plan-audit.md`.

Completion criterion. `$APL_RUN_DIR/plan-audit.md` exists on disk listing the declared plan path, every target path, its binary acceptance criterion, and its rollback command.

### Step 2. Author or verify

Execute the active mode (`references/plan-authoring-discipline.md` in Author mode, `references/auditor-and-evaluator-discipline.md` in Verification mode, `references/audit-response-discipline.md` in Audit-response mode).

Completion criterion. In Author or Audit-response mode, the declared plan file contains numbered tasks, binary acceptance criteria, and exact verification commands. In Verification mode, `$APL_RUN_DIR/plan-audit.md` records every defect with a rule ID and leaves the target plan file unmodified.

### Step 3. Evidence seal (`Author` and `Audit-response` modes)

Run every verification command declared in the plan and save raw stdout verbatim under `$APL_RUN_DIR/plan-evidence/`, linking each evidence file path inside the plan.

Completion criterion. `$APL_RUN_DIR/plan-evidence/` contains one non-empty stdout capture per verification command and the declared plan file references every capture path.

### Step 4. Submission gate

Audit readiness against `references/plan-readiness-checklist.md`, present the plan path and `$APL_RUN_DIR` evidence paths to the user, and persist explicit approval to `$APL_RUN_DIR/plan-approval.json` (`approved: true` and `plan_path`). Never seal a task before approval is written on disk.

Completion criterion. `$APL_RUN_DIR/plan-approval.json` exists on disk with `"approved": true` and the verified `plan_path`, passing `python3 -m json.tool "$APL_RUN_DIR/plan-approval.json" >/dev/null`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| APA-1 | Disjunctive gate | Combines plan approval and audit report approval into one exit | No single deterministic artifact proves readiness | Split completion criteria explicitly by active mode |
| APA-2 | Contradictory write gate | Forbids plan writes in `<HARD-GATE>` while requiring them in Step 2 | Forces the agent to break its own write boundary | Carve the declared plan path explicitly into `<HARD-GATE>` |
| APA-3 | Undefined mode traversal | Lists modes without naming which steps each mode runs | Verification mode accidentally runs authoring steps | Declare exact step ranges per mode before Step 1 |
| APA-4 | Unsealed chat approval | Treats conversational "ok" as a sealed approval | Leaves zero machine-checkable audit trail | Persist approval to `$APL_RUN_DIR/plan-approval.json` |
| APA-5 | Singleton root state | Writes `plan-audit.md` directly into `.agents/state/` root | Collides across concurrent planning runs | Isolate all state under `.agents/state/agent-planning/$APL_RUN_ID/` |

## Boundary isolation

Confine writes strictly to the declared plan file and `$APL_RUN_DIR`. Never modify application source code, test suites, database schemas, or config files while a plan is open without a recorded amendment and rollback command.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Write isolation | Zero edits outside declared plan path and `$APL_RUN_DIR` |
| Mode routing | Active mode declared before Step 1 with exact step traversal |
| Empirical seal | Raw stdout captured under `$APL_RUN_DIR/plan-evidence/` for every command |
| Approval artifact | `$APL_RUN_DIR/plan-approval.json` valid JSON with `"approved": true` |
