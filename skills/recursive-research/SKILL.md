---
name: recursive-research
description: Use when researching a topic to expert depth, tiering sources by reliability, or mapping state of the art before a design spec or plan. Don't use for session summaries (use summarize), code reviews (use code-review), or packaging external advisor prompts (use web-advisor-prompt).
---

# Recursive research

Research a topic to verifiable depth before authoring a design spec or plan. Run bounded cycles targeting the least-covered thread, tier every source, checkpoint after each cycle, and stop only when all five fitness criteria pass or the cycle cap trips.

<HARD-GATE>
Write-Target Boundary. Write evidence exclusively inside `.agents/research/<slug>/` (kebab-case `<slug>` at most 40 characters). Never edit application source code, database schemas, migrations, config files, or caller spec files during research.
</HARD-GATE>

## Modes

Declare one operating mode before Step 1:
- **Cycle mode (default).** Execute Steps 1 through 6 across 3 to 5 seed threads until all five fitness criteria pass or the cycle cap trips.
- **Targeted mode.** Answer one bounded caller question (such as from `brainstorming`) across top-tiered sources, skip cross-thread synthesis, and write `.agents/research/<slug>/brief.md`.

## Reference quick routing

| Research phase | Reference module | Load trigger |
|---|---|---|
| Source reliability tiering | [references/source-tiering.md](references/source-tiering.md) | Load in Step 3 and Step 4 when selecting seed sources and assigning T1, T2, T3, or Rejected |
| Decision matrix and inversion | [references/decision-frameworks.md](references/decision-frameworks.md) | Load in Step 2, Step 4, and Step 5 for weighted scoring and Munger inversion |
| Cycle checkpoint and resume | [references/cycle-protocol.md](references/cycle-protocol.md) | Load at every Step 4 checkpoint and when resuming an existing `.agents/research/<slug>/state.md` |

## Workflow

Follow the steps required by the active mode in sequence.

### Step 1. Intake and state initialization

Establish topic, evidence scope (web, local files, or both), priority or excluded sources, and cycle cap (default `8`). In Cycle mode, confirm these parameters with the user in one line; in Targeted mode invoked by a caller skill, ingest parameters directly from the caller envelope without pausing for chat confirmation.

Initialize `$RR_DIR=".agents/research/<slug>"` (`mkdir -p "$RR_DIR"`) with `state.md`, `threads.md`, `findings.md`, and the four source ledgers. If `$RR_DIR/state.md` already exists, read it, report the last completed cycle and next thread, and resume instead of restarting.

Completion criterion. `$RR_DIR/state.md` exists on disk recording the topic, scope, mode, cycle cap, and active cycle number.

### Step 2. Seed threads

List 5 to 8 candidate threads, score coverage, perspective diversity, source access, and relevance via `references/decision-frameworks.md`, and keep the top 3 to 5. Run Munger inversion to surface a dropped dissenting school or counter-position; add it and rescore if a blind spot appears. In Targeted mode, keep one bounded thread and advance to Step 3.

Completion criterion. `$RR_DIR/threads.md` exists on disk listing kept threads with scores and dropped candidates with explicit reasons.

### Step 3. Source plan

Tier every candidate source (`T1`, `T2`, `T3`, or `Rejected`) per `references/source-tiering.md`. Reject sources lacking a named author, empirical data, or verifiable citation trail. Record tier, URL, author, date, and rationale in the matching ledger.

Completion criterion. Every consulted source appears in one of the four ledgers under `$RR_DIR/` with an explicit tier, URL, and rationale, leaving zero untiered sources.

### Step 4. Cycle execution

Execute one cycle at a time (in Targeted mode, execute one focused cycle and skip directly to Step 6):
1. Select the lowest-coverage thread.
2. Score candidate sources via `references/decision-frameworks.md`, then invert the selection to include a contradicting source.
3. Open primary sources directly and harvest verifiable facts, metrics, and attributed quotes; update the matching source ledgers.
4. Write `$RR_DIR/cycle-NN.md` (thread, sources, new findings, cross-thread links, open questions) and update `$RR_DIR/state.md` (cycle count, per-thread coverage, saturation ratio) per `references/cycle-protocol.md`.

Completion criterion. `$RR_DIR/cycle-NN.md` and `$RR_DIR/state.md` exist on disk with matching cycle numbers and reconciled findings counts.

### Step 5. Fitness check (`Cycle` mode only)

Evaluate all five measurable criteria and record results in `$RR_DIR/state.md` and `$RR_DIR/gaps.md`:
1. Per-thread coverage (subtopics with at least one `T1` or `T2` source divided by total required subtopics) reaches `>= 80%` on every seed thread with numerator and denominator recorded.
2. Every thread holds at least 3 `T1` sources (or 2 `T1` plus 3 `T2` where fewer than 3 `T1` sources exist).
3. Saturation stays `<= 5%` for three consecutive cycles.
4. Munger inversion over the current knowledge state is written to `$RR_DIR/gaps.md`.
5. At least 3 explicit cross-thread links exist.

Advance to Step 6 only when all five pass, or when the cycle cap trips (listing failed criteria by number rather than claiming expert depth).

Completion criterion. `$RR_DIR/state.md` records pass or fail with measured values for all five criteria and `$RR_DIR/gaps.md` contains the current inversion analysis.

### Step 6. Close and hand back

In Cycle mode, write `$RR_DIR/synthesis.md` (per-thread findings, contradictions, open gaps), `$RR_DIR/gaps.md` (unknowns, conflicting sources, source bias), and `$RR_DIR/actions.md` (next actions), then ask whether to close, deepen a gap, add a thread, or continue.

In Targeted mode, write `$RR_DIR/brief.md` containing topic and bounded question, findings grouped by layer or subsystem, citations (`title`, `url`, `tier`), rejected sources with reasons, and open gaps with caller risk, then return the path to the caller.

Completion criterion. In Cycle mode, `$RR_DIR/synthesis.md`, `$RR_DIR/gaps.md`, and `$RR_DIR/actions.md` exist on disk naming at least one open gap. In Targeted mode, `$RR_DIR/brief.md` exists on disk with cited rules, tiers, and open risks.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
|---|---|---|---|---|
| RR-1 | Flat search | Repeats synonym queries without opening primary sources | Produces zero verifiable primary evidence | Open primary sources and harvest attributed facts |
| RR-2 | Comfort sourcing | Accepts the first confirming article without counter-search | Hides dissenting evidence and architectural caveats | Add the contradicting source surfaced by inversion |
| RR-3 | Missing checkpoint | Runs multiple cycles in memory without writing `cycle-NN.md` | Loses research state on context compaction | Write `cycle-NN.md` and update `state.md` every cycle |
| RR-4 | Uncited Tier 3 claim | Promotes a secondary post lacking data or citations | Corrupts downstream specs with unverified claims | Reject the source and log rationale in Rejected ledger |
| RR-5 | Unmeasured depth claim | Declares research complete without computing the five metrics | Produces false confidence on thin coverage | Record exact pass or fail numbers in `$RR_DIR/state.md` |

## Boundary isolation

Write evidence exclusively inside `.agents/research/<slug>/`. Leave application source code, database schemas, migrations, config files, and caller spec or plan files untouched.

## Quick audit checklist

| Check | Passing condition |
|---|---|
| State and slug | `.agents/research/<slug>/state.md` uses kebab-case `<= 40` chars and tracks active cycle |
| Source ledgers | Every consulted source carries tier, URL, author or date, and rationale |
| Cycle checkpoints | `cycle-NN.md` exists for every completed cycle and matches `state.md` |
| Fitness proof | All five criteria carry measured values in `state.md` or failed criteria listed on cap trip |
| Handoff artifact | `synthesis.md`, `gaps.md`, `actions.md` (Cycle) or `brief.md` (Targeted) written inside `$RR_DIR` |
