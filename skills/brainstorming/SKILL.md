---
name: brainstorming
description: Use when scoping new features, exploring architectural requirements, planning refactors, stress-testing design decisions, or designing greenfield components before writing implementation plans or code. Don't use for writing implementation plans (use writing-plans), direct code implementation (use executing-plans), authoring agent skills (use writing-for-agents), or generating commit messages (use conventional-commit).
---

# Brainstorming ideas into designs

Convert raw requirements into verified, user-approved technical designs before planning or modifying code.

<HARD-GATE>
Write-Target Boundary. Write only to `$BRA_RUN_DIR` (defaulting to `.agents/state/brainstorming/$BRA_RUN_ID`), `.agents/research/<slug>/`, `.agents/scratch/prototypes/`, and `docs/specs/`. Never modify production code or invoke implementation skills before the user approves the final design specification (`lifecycle_state: spec-approved`).
</HARD-GATE>

## Modes

Classify the request before Step 1:
- **Branch 1 (modify existing code).** Refactoring, architectural bug fixes, or framework alignment in existing modules.
- **Branch 2 (net-new capability).** Greenfield features, utilities, or workflows with no existing implementation.
- **Hybrid (both).** Run Branch 1 Steps 1 to 2 on touched existing modules, then Branch 2 Steps 1 to 3 for scope, grilling, and approach selection.

All branches feed into `## Design presentation and documentation` before invoking `writing-plans`; never invoke implementation skills directly from `brainstorming`.

## Reference quick routing

| Target scope | Reference module | Load trigger |
|---|---|---|
| Structured frontier grilling | [references/grilling.md](references/grilling.md) | Load in Branch 2 Step 2 for complex requirements, unclear scope, or explicit stress testing |
| Scaling, state, and ADR filters | [references/architecture-and-domain.md](references/architecture-and-domain.md) | Load when evaluating approaches, data scaling, domain boundaries, or ADR exclusion gates |
| Subagent spec self-review | [references/spec-document-reviewer-prompt.md](references/spec-document-reviewer-prompt.md) | Load in Design Step 2 when delegating spec review to a subagent |

## Workflow

Bind run-scoped state paths once before Step 1 and keep the same `BRA_RUN_ID` across all steps:

```zsh
BRA_RUN_ID="${BRA_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
BRA_RUN_DIR="${BRA_RUN_DIR:-.agents/state/brainstorming/$BRA_RUN_ID}"
mkdir -p "$BRA_RUN_DIR"
```

## Branch 1. Check existing code and plan changes

Run this branch when modifying existing modules, moving boundaries, or aligning with framework conventions.

### Step 1. Read external standards

Gather 3 to 5 trusted external sources tiered as T1 (official documentation), T2 (core contributor RFCs), or T3 (verified engineering guides):

* Invoke `recursive-research` in Targeted mode for cross-domain topics.
* When `recursive-research` is unavailable or scope spans few sources, inspect sources directly using this citation envelope:

```yaml
source_urls: ["<url-1>", "<url-2>"]
required_fields: ["title", "url", "tier", "applicable_rule", "risk", "open_gap"]
forbidden: ["summary without citation", "paraphrased source claims"]
```

Completion criterion. `.agents/research/<slug>/brief.md` exists on disk with checked source URLs, tiers, applicable rules, and open risks.

### Step 2. Audit existing code

Inspect files, configs, queries, and tests across every touched module and sort findings into three groups:

1. Good code adhering to standards that stays untouched to prevent regressions.
2. Bad code containing anti-patterns, leaky abstractions, or tight coupling.
3. Missing code covering absent abstractions, typed entities, endpoints, or service layers.

Record exact `file.ext:line`, symbol name, and verbatim read or command evidence under `## Code audit` in `$BRA_RUN_DIR/context.md`.

Completion criterion. `$BRA_RUN_DIR/context.md` exists on disk with `file.ext:line` citations and verbatim evidence for every item, containing zero speculative words (`guess`, `likely`, `probably`).

### Step 3. Compare options and select one

Formulate 2 to 3 distinct approaches (including retaining current behavior, with the recommended option first):

* Evaluate each option across blast radius on running code, caller breaking changes, concurrency and `/tmp` races, `noexcept`/OOM partial failure handling, `malloc(0)`/`sz=0` zero-size edges, testability, implementation complexity, and future extensibility.
* Check data scaling, state lifecycle, domain seams, and systems failure-mode gates against `references/architecture-and-domain.md`.
* Write the comparison to `$BRA_RUN_DIR/approach.md` and obtain explicit user confirmation before drafting specs.

Completion criterion. `$BRA_RUN_DIR/approach.md` exists on disk and records the user-confirmed option slug.

## Branch 2. Design new features

Run this branch when designing net-new capabilities, interfaces, utilities, or workflows.

### Step 1. Bound the scope

Inspect repository files, configs, and recent commits to establish existing conventions:

* Split requests spanning multiple independent subsystems into separate sub-projects.
* Carry the first sub-project through the full design lifecycle before starting subsequent ones.
* Record in-scope subsystems, excluded subsystems, and single-plan bounds under `## Scope` in `$BRA_RUN_DIR/context.md`.

Completion criterion. `$BRA_RUN_DIR/context.md` exists on disk with `## Scope` listing in-scope subsystems, excluded subsystems, and single-plan bounds.

### Step 2. Ask questions and grill

Eliminate hidden assumptions through structured dialogue:

* Run autonomous codebase fact-finding first; never ask for facts discoverable from files, configs, or git history.
* For simple features, ask one question at a time with fixed options and a concrete recommendation.
* For complex or ambiguous requirements, apply `references/grilling.md` and ask frontier rounds capped at 4 rounds total.
* If decisions remain open after 4 rounds or the user delegates them, lock concrete defaults under `## Assumptions` in `$BRA_RUN_DIR/context.md`.

Completion criterion. `$BRA_RUN_DIR/context.md` contains `## Requirements` and `## Assumptions` with zero unresolved blocking questions within the 4-round cap.

### Step 3. Explore approaches and prototype spikes

Formulate 2 to 3 approaches with explicit trade-offs, place the recommendation first, and obtain user confirmation:

* Validate domain boundaries against `references/architecture-and-domain.md`; split unrelated coupled domains with cited rationale.
* For open UI tasks lacking visual direction, present three contrasting aesthetic directions.
* When visual ergonomics or complex state requires live validation, emit `.agents/scratch/prototypes/<variant-id>/spike-brief.md` and invoke the `prototype` skill (or native browser preview tooling); lock the chosen variant in `.agents/scratch/prototypes/<variant-id>/PROTOTYPE_LOCK.md` before proceeding.

Completion criterion. `$BRA_RUN_DIR/approach.md` exists on disk with the user-confirmed approach and `PROTOTYPE_LOCK.md` path whenever a spike ran.

## Design presentation and documentation

### Step 1. Present design and write draft spec

Walk the user through system boundaries, data shapes and schemas, interfaces and endpoints, error handling, and the verification checklist. Once aligned, classify the artifact with objective triggers and bind `BRA_SPEC_PATH`:

* Write an **ADR** (`artifact_type: adr` at `docs/specs/YYYY-MM-DD-<topic>-adr.md`) if ANY trigger applies (modifies database schemas, persistent storage, or irreversible migrations; adds or alters public APIs, CLI contracts, cross-service boundaries, or auth models; introduces external dependencies or changes core state and concurrency architecture).
* Otherwise write a transient **Component Spec** (`artifact_type: component-spec` at `docs/specs/YYYY-MM-DD-<topic>-spec.md`) purged later by `executing-plans`, checking `references/architecture-and-domain.md` for naming and exclusion gates.

Prepend this YAML header with `lifecycle_state: draft` (never `spec-approved` before Step 3) and populate all seven required sections (Title, Status set to `Proposed`, Context, Decision covering component bounds and target files without full implementation code, Alternatives considered, Consequences, and Verification plan):

```yaml
---
artifact_type: adr | component-spec
lifecycle_state: draft
source_skill: brainstorming
next_skill: writing-plans
source_spec: <$BRA_SPEC_PATH>
selected_option: <option-slug>
in_scope_paths: ["<path-1>"]
verification_entrypoints: ["<test-command>"]
---
```

Completion criterion. The classified spec at `$BRA_SPEC_PATH` exists on disk with `lifecycle_state: draft` and all seven required sections populated.

### Step 2. Adversarial spec review in isolated context

Dispatch `references/spec-document-reviewer-prompt.md` against `$BRA_SPEC_PATH` in a zero-history isolated context (in T3 Code via `create_threads` -> `t3_thread_wait` -> `t3_thread_read`; in other harnesses via a fresh subagent with zero inherited author transcript) checking completeness, disk-verified `file.ext:line` citations, concurrency/`/tmp` races, `noexcept`/OOM partial failures, `sz=0` boundaries, entity consistency, and single-plan scope fit. For high-stakes specs, pipe the saved review reply through `web-advisor-prompt/scripts/audit_response.py --response <file>`. Fix all blocking defects before user review and record the outcome in `$BRA_RUN_DIR/approach.md`.

Completion criterion. `! grep -En '\b(TODO|TBD|FIXME)\b' "$BRA_SPEC_PATH"` exits with status `0` and `$BRA_RUN_DIR/approach.md` records spec self-review as passed.

### Step 3. User review gate and handoff

Present `$BRA_SPEC_PATH` for explicit user confirmation. On change requests, update the spec and re-run Step 2, capping revision cycles at 3 rounds before halting to escalate unresolved blockers. Once explicitly approved, promote `lifecycle_state: draft` to `lifecycle_state: spec-approved` and Status from `Proposed` to `Accepted` in `$BRA_SPEC_PATH`, then invoke `writing-plans` with `$BRA_SPEC_PATH` (if `writing-plans` is absent in the runtime, stop after persisting `spec-approved` and state the next planning command). Never invoke coding skills from `brainstorming`.

Completion criterion. `grep -q '^lifecycle_state: spec-approved$' "$BRA_SPEC_PATH"` exits with status `0` after explicit user approval and handoff status is recorded in `$BRA_RUN_DIR/approach.md`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| BRA-1 | Disjunctive exit | Ends a step on unrecorded or ambiguous paths | Downstream skills cannot locate outputs | Anchor each step to one run-scoped path or exit code |
| BRA-2 | Uncheckable scope | Claims single-plan fit without recording bounds | Scope creep returns after sign-off | Persist bounded scope under `## Scope` in `$BRA_RUN_DIR/context.md` |
| BRA-3 | Premature approval stamp | Writes `lifecycle_state: spec-approved` before review | Unapproved drafts trigger execution or purge | Emit `lifecycle_state: draft` in Step 1; promote to `spec-approved` in Step 3 |
| BRA-4 | Design before evidence | Proposes approaches before auditing touched code | Design violates existing module contracts | Complete Branch 1 Steps 1 and 2 before comparing options |
| BRA-5 | Endless grilling loop | Asks unbounded frontier or revision rounds | Agent stalls in questioning paralysis | Enforce 4-round grilling cap and 3-round spec revision cap |
| BRA-6 | Spec code leakage | Embeds full implementation code in the design spec | Bypasses planning and violates write gate | Restrict Decision to interface contracts, schemas, and target paths |

## Boundary isolation

Keep all brainstorming writes inside `$BRA_RUN_DIR`, `.agents/research/<slug>/`, `.agents/scratch/prototypes/`, and `docs/specs/`. Keep schemas, API contracts, and shell snippets POSIX-compliant, stack-agnostic, and free of premature implementation code.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Hard gate | Zero files modified outside allowed brainstorming write paths |
| Evidence audit | `$BRA_RUN_DIR/context.md` lists Good, Bad, and Missing code with verbatim `file.ext:line` citations |
| Bounded loops | Grilling capped at 4 rounds with locked assumptions; spec revisions capped at 3 rounds |
| Spec integrity | `$BRA_SPEC_PATH` passes placeholder grep and promotes to `lifecycle_state: spec-approved` only after sign-off |
| Zero leakage | Decision defines contracts, schemas, and target paths without implementation code |
