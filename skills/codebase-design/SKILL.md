---
name: codebase-design
description: Use when designing module interfaces, evaluating abstraction depth, identifying code seams, or turning shallow pass-through wrappers into deep modules. Don't use for syntax standardization (use s13n), bug root-cause investigation (use systematic-debugging), or direct implementation (use executing-plans).
---

# Codebase design

Design deep modules that hide substantial complexity behind minimal interfaces, sit at real seams, and stay directly testable through their public contract.

<HARD-GATE>
Write-Target Boundary. Declare `CBD_RUN_ID` before Step 1 and emit all design artifacts exclusively inside `$CBD_RUN_DIR` (defaulting to `.agents/state/codebase-design/$CBD_RUN_ID`). Never create, edit, or delete files under `src/`, `app/`, `packages/`, `database/`, `tests/`, `references/`, or any production source tree. Any production code write requires a subsequent `executing-plans` invocation on a user-approved plan.
</HARD-GATE>

## Modes

Declare the design mode before Step 1:
- **Greenfield mode (default).** Draft bounded contexts, initial schemas, and deep module interfaces from scratch.
- **Refactor mode.** Audit existing migrations, schemas, and call sites to collapse shallow wrappers and encapsulate complexity behind deep modules.

## Reference quick routing

| Target scope | Reference module | Load trigger |
|---|---|---|
| Exploratory alternative interfaces | [references/design-it-twice.md](references/design-it-twice.md) | Load in Step 2 when running parallel Design It Twice exploration |
| Churn hotspots and deletion test | [references/codebase-health-and-hotspots.md](references/codebase-health-and-hotspots.md) | Load in Step 3 when auditing co-change churn or shallow pass-through wrappers |
| Dependency seams and adapters | [references/deepening.md](references/deepening.md) | Load in Step 3 when classifying in-process vs cross-boundary dependencies |
| Composite UI event ordering | [references/recipes.md](references/recipes.md) | Load when designing interactive UI component props, event handlers, or `data-slot` contracts |

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `CBD_RUN_ID` across all steps:

```zsh
CBD_RUN_ID="${CBD_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
CBD_RUN_DIR="${CBD_RUN_DIR:-.agents/state/codebase-design/$CBD_RUN_ID}"
mkdir -p "$CBD_RUN_DIR"
```

### Step 1. Domain context and schema ingestion

Read repository convention docs (`AGENTS.md`, `CODEBASE.md`, `CLAUDE.md`) and verify disk-backed schemas (`database/migrations/`, `prisma/schema.prisma`, `src/db/`) before naming entities:

* Ground every attribute, foreign key, and relation in verified schema files; never invent columns from memory.
* For greenfield repositories without migrations, mark `greenfield_init: true` and declare initial entities explicitly.
* Write verified domain nouns, bounded contexts, and schema paths to `$CBD_RUN_DIR/context.md`.

Completion criterion. `$CBD_RUN_DIR/context.md` exists on disk grounding every proposed entity and attribute in verified repository schema paths (or explicit `greenfield_init: true`).

### Step 2. Design It Twice offer

Offer a parallel exploratory design pass before locking one interface:

> "Do you want to run a Design It Twice pass with parallel subagents to explore 2 to 3 contrasting interface designs, or proceed directly with a single design?"

If accepted, load `references/design-it-twice.md` and dispatch fresh isolated subagents for each candidate design. Record `design_it_twice: accepted` or `design_it_twice: declined` in `$CBD_RUN_DIR/decision.md`.

Completion criterion. `$CBD_RUN_DIR/decision.md` exists on disk matching `grep -Eq '^design_it_twice: (accepted|declined)$' "$CBD_RUN_DIR/decision.md"`.

### Step 3. Deep module and seam formulation

Formulate the module contract in `$CBD_RUN_DIR/interface-spec.md`:

1. **Deletion test and hotspots.** Apply `references/codebase-health-and-hotspots.md`; delete or merge shallow wrappers whose complexity vanishes upon removal.
2. **Depth over line count.** Minimize public methods and parameters, favor pure return values, and keep callers plus tests crossing the same external seam without leaking test hooks.
3. **Seam and reuse discipline.** Classify dependencies per `references/deepening.md`. Never introduce an interface port until at least two concrete adapters exist. Follow reuse order (existing repo helper, standard library, installed dependency, minimum new code) and mark intentional bounds with `shortcut: <limit>, <when to upgrade>` without cutting auth, data-loss, or accessibility invariants.
4. **Subtract first and purge shims.** Sequence dead-code deletion before additions, migrate all in-tree callers in the same wave, and avoid forwarding shims. Consult `references/recipes.md` (`CBD-EVENT-ORDERING`) for interactive UI prop and event ordering.

Completion criterion. `$CBD_RUN_DIR/interface-spec.md` exists on disk with headings `## Inputs`, `## Outputs`, `## Error states`, and `## Seam placement`.

### Step 4. User review gate

Present module responsibility, public interface signature, seam classifications, and public-seam test strategy for explicit user approval. On change requests, update `$CBD_RUN_DIR/interface-spec.md` and re-present (capped at 3 revision cycles before halting on unresolved blockers). Once approved, write `status: approved` to `$CBD_RUN_DIR/approval.md`.

Completion criterion. `$CBD_RUN_DIR/approval.md` exists on disk matching `grep -q '^status: approved$' "$CBD_RUN_DIR/approval.md"`.

### Step 5. Transition to implementation planning

Invoke `writing-plans` passing `source_skill: codebase-design`, `source_spec_path: $CBD_RUN_DIR/interface-spec.md`, and `mode: Author`, then record `plan_path` and `spec_path` in `$CBD_RUN_DIR/handoff.json`.

Completion criterion. `$CBD_RUN_DIR/handoff.json` exists on disk with non-empty `plan_path` and `spec_path` matching `$CBD_RUN_DIR/interface-spec.md`.

## Core vocabulary

| Term | Definition | Avoid substituting |
| --- | --- | --- |
| Module | Discrete unit pairing an interface with hidden implementation | Component, service, unit |
| Interface | Full caller contract (types, invariants, ordering, errors, latency traits) | API, signature |
| Implementation | Hidden internal code body behind the interface | Adapter |
| Depth | Behavior delivered per unit of interface complexity learned | Lines-of-code ratio |
| Seam | Point where behavior changes without editing callers | Boundary |
| Adapter | Concrete implementation satisfying an interface at a seam | Infrastructure, driver |
| Locality | Concentration of related change, knowledge, and bugs in one place | Cohesion |

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| CBD-1 | Shallow pass-through | Wraps one underlying call with matching parameters | Adds indirection cost with zero abstraction gain | Inline or merge into a deeper owning module |
| CBD-2 | Single-adapter port | Creates an abstract interface for one concrete dependency | Adds speculative boilerplate without a real seam | Wait until at least two concrete adapters exist |
| CBD-3 | Invented schema fields | Designs entities from memory without reading migrations | Produces mismatched column names and runtime failures | Ground every field in Step 1 `$CBD_RUN_DIR/context.md` |
| CBD-4 | Leaked test hooks | Adds test-only parameters or exports to public interfaces | Couples tests to internals and pollutes caller contracts | Test exclusively through the public caller seam |
| CBD-5 | Lingering internal shim | Leaves forwarding aliases for deprecated internal APIs | Fragments call sites and doubles maintenance burden | Migrate all in-tree callers and delete legacy APIs in one wave |
| CBD-6 | Premature code write | Edits production source files during design exploration | Bypasses user review and violates `<HARD-GATE>` | Emit specs to `$CBD_RUN_DIR` and hand off to `writing-plans` |
| CBD-7 | Ambient mutable state | Stores mutable state in global singletons, module-level variables, or function-local statics instead of an owning instance | Leaks state across concurrent instances and breaks isolated public-seam tests | Move mutable state into an owning instance and pass dependencies explicitly via constructor, arguments, or closure binding |
| CBD-8 | Duplicated policy across adapters | Copying non-trivial transformation math, state decoding, or business policy into each platform or backend adapter instead of a shared platform-neutral module | Bug fixes and edge-case patches diverge across adapters and multiply maintenance cost | Extract shared policy and transformation logic into one platform-neutral module and keep each adapter strictly to thin device, OS, or transport glue |

## Boundary isolation

Design interfaces, seams, and contracts strictly inside `$CBD_RUN_DIR`. Never edit production source files, run database migrations, or touch `references/` during design work.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Schema grounding | `$CBD_RUN_DIR/context.md` cites real migrations or `greenfield_init: true` |
| Depth and seams | Deletion test passed; zero single-adapter ports; zero leaked test hooks |
| Subtraction and shims | Dead code removed first; in-tree caller migration plan omits legacy shims |
| Approval and handoff | `$CBD_RUN_DIR/approval.md` approved and `$CBD_RUN_DIR/handoff.json` links `writing-plans` |
