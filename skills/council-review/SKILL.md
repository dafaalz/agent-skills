---
name: council-review
description: Use when orchestrating an adversarial review council of independent specialized reviewer threads to stress-test designs, interactions, and accessibility. Don't use for single-thread code reviews (use code-review), single-perspective UI heuristic checks (use ui-ux-review), or greenfield design ideation (use brainstorming).
---

# Council review

Orchestrate three isolated adversarial reviewer seats (visual, interaction, and accessibility for web apps, or domain-partitioned subsystem seats for native/runtime repos), scoring reductively from `10.00` with no zero floor until every seat clears `9.00`.

<HARD-GATE>
Write-Target Boundary. Declare `CNL_RUN_ID` before Step 1 and store all council artifacts under `$CNL_RUN_DIR` (defaulting to `.agents/state/council-review/$CNL_RUN_ID`). In Audit mode, never modify tracked repository files. In Remediation mode, edit only files directly cited by verified council findings; never alter package manifests or database schemas unless explicitly cited. Reviewer threads must never inspect sibling threads or edit repository files.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Audit mode (default).** Run Steps 1 through 3 read-only to discover caller runtime, dispatch three isolated reviewer threads, and emit `$CNL_RUN_DIR/council-verdict.md`.
- **Remediation mode.** Run Steps 1 through 4 to fix reported defects, verify builds and tests, and re-evaluate failing seats up to 3 remediation rounds until every seat exceeds `9.00`.

## Reference quick routing

| Council concern | Reference module | Load trigger |
|---|---|---|
| Thread dispatch and state schema | [references/orchestration-protocol.md](references/orchestration-protocol.md) | Always load in Step 1 and Step 2 for `t3-code` capability discovery and thread dispatch |
| Seat and re-evaluation prompts | [references/council-prompts.md](references/council-prompts.md) | Load in Step 2 for initial seat prompts and Step 4 for failing-seat re-evaluation |
| Reductive scoring rubric | [references/scoring-rubric.md](references/scoring-rubric.md) | Load in Step 3 to validate starting `10.00` score and deduction tiers |

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `CNL_RUN_ID` across all steps:

```zsh
CNL_RUN_ID="${CNL_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
CNL_RUN_DIR="${CNL_RUN_DIR:-.agents/state/council-review/$CNL_RUN_ID}"
mkdir -p "$CNL_RUN_DIR"
```

### Step 1. Discover caller environment and target

Query `orchestrator_capabilities` from `t3-code` per `references/orchestration-protocol.md`. Never hardcode unverified models; use an explicit user-named provider, model, and options when validated in capabilities, otherwise inherit `inheritedProviderInstanceId`, `inheritedModel`, and `inheritedOptions`. Identify the preview URL or native target paths and write `$CNL_RUN_DIR/discovery.json`.

Completion criterion. `$CNL_RUN_DIR/discovery.json` exists on disk with `inheritedProviderInstanceId`, `inheritedModel`, `inheritedOptions`, and `target_url`.

### Step 2. Dispatch three independent reviewer threads

Format three isolated seat prompts (using `references/council-prompts.md` for web UI targets, or three disjoint subsystem scopes for native/backend repos). Dispatch all three seats in parallel via `delegate_task` (`mode: "async"`, `role: "review"`) using verified `providerInstanceId`, `model`, and `options` without sharing sibling context (use `create_threads` only when the user explicitly requests top-level threads), and save all three IDs to `$CNL_RUN_DIR/council-session.json`.

Completion criterion. `$CNL_RUN_DIR/council-session.json` exists on disk with exactly three isolated reviewer thread IDs.

### Step 3. Collect audits and synthesize verdict

Wait for every thread via `t3_thread_wait`, read results via `t3_thread_read`, and validate against `references/scoring-rubric.md` (starting score `10.00`, deductions mapped to `Fatal Flaw`, `Structural Flaw`, `Serious Flaw`, or `Cosmetic Flaw`, and exact `file.ext:line` plus DOM or visual evidence). Compute `min(Score_Visual, Score_Motion, Score_A11y)` and write `$CNL_RUN_DIR/council-verdict.md`. Halt here in Audit mode.

Completion criterion. `$CNL_RUN_DIR/council-verdict.md` exists on disk with validated scores, itemized deductions for all three seats, and the compound minimum score.

### Step 4. Remediate defects and re-evaluate (`Remediation` mode only)

If `min(Score_Visual, Score_Motion, Score_A11y) > 9.00`, write `$CNL_RUN_DIR/audit-signoff.json` and finish. Otherwise enter the bounded remediation loop (maximum 3 rounds):

1. Apply targeted code fixes strictly for cited files and run project tests plus preview build verification.
2. Send the re-evaluation prompt from `references/council-prompts.md` to failing threads via `t3_thread_send`, wait via `t3_thread_wait`, and read updated scores via `t3_thread_read`.
3. If any seat remains at or below `9.00` after Round 3, halt and write remaining blockers to `$CNL_RUN_DIR/escalation.md` for user direction.

Completion criterion. `$CNL_RUN_DIR/audit-signoff.json` exists with all three seat scores strictly greater than `9.00` (or `$CNL_RUN_DIR/escalation.md` records unresolved defects after Round 3).

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| CNC-1 | Provider drift | Hardcodes an unverified provider or ignores a user-requested override | Runs reviewers on mismatched or unsupported models | Validate user overrides or inherited defaults against `orchestrator_capabilities` |
| CNC-6 | Top-level thread sprawl | Calls `create_threads` for routine council seats without user request | Pollutes the top-level thread list and conflicts with delegate orchestration | Dispatch parallel council seats with `delegate_task` (`mode: "async"`) |
| CNC-2 | Cross-thread contamination | Allows reviewer seats to read sibling thread outputs | Replaces independent adversarial review with herd bias | Enforce isolated zero-sibling-read prompts per seat |
| CNC-3 | Inflationary scoring | Starts from `0` and adds points for working features | Masks fatal defects behind unrelated aesthetic praise | Enforce uncapped reductive scoring strictly from `10.00` |
| CNC-4 | Premature average exit | Declares pass when the mean of three seats exceeds `9.00` | Ships fatal defects hidden in one failing seat | Gate completion strictly on `min(scores) > 9.00` |
| CNC-5 | Unbounded remediation loop | Retries failing seats indefinitely without a round ceiling | Burns token budget on unresolved architectural conflicts | Cap remediation at 3 rounds and write `$CNL_RUN_DIR/escalation.md` |

## Boundary isolation

Keep reviewer threads strictly read-only and isolated from each other. Confine council state to `$CNL_RUN_DIR` and restrict Remediation edits strictly to cited UI defects verified by tests and preview builds.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Environment discovery | `$CNL_RUN_DIR/discovery.json` captures inherited provider, model, options, and URL |
| Thread isolation | Three independent threads created in one call with zero cross-thread reads |
| Reductive rubric | Every seat starts at `10.00` with cited `file.ext:line` deductions |
| Passing gate | `min(scores) > 9.00` in `$CNL_RUN_DIR/audit-signoff.json` or escalated after Round 3 |
