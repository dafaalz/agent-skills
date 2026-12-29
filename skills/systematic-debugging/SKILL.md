---
name: systematic-debugging
description: Use when debugging bugs, test failures, unexpected behavior, or performance regressions before proposing fixes. Don't use for feature scoping (use brainstorming), writing test suites (use testing-patterns), direct implementation (use executing-plans), or routine refactoring (use codebase-design).
---

# Systematic debugging

Isolate the root cause before proposing or writing any fix. Symptom patches mask structural defects and introduce secondary regressions.

<HARD-GATE>
Write-Target Boundary. Declare `DBG_RUN_ID` before Step 1 and store investigation notes under `$DBG_RUN_DIR` (defaulting to `.agents/state/systematic-debugging/$DBG_RUN_ID`). In Diagnosis mode (and throughout Steps 1 through 3), never edit production source code or propose fixes before Step 1 isolates the root cause. In Remediation mode, confine edits strictly to the verified root cause and targeted regression tests; never refactor unrelated code.
</HARD-GATE>

## Modes

Declare the active operating mode before Step 1:
- **Diagnosis mode (default).** Execute Steps 1 through 3 read-only to reproduce the failure, isolate the root cause, and confirm a single hypothesis with probe data.
- **Remediation mode.** Execute Steps 1 through 4 to write a red regression test, apply a surgical root-cause fix, purge debug probes, and verify full resolution.

## Reference quick routing

Load reference manuals on demand:

| Debugging domain | Reference module | Load trigger |
| --- | --- | --- |
| Minimal red loops and redaction | [references/reproduction-and-loops.md](references/reproduction-and-loops.md) | Load in Step 1 for runner loops, flakiness amplification, minimization, and credential redaction |
| Upstream call-stack tracing | [references/root-cause-tracing.md](references/root-cause-tracing.md) | Load in Step 1 when bad values originate deep in the call stack |
| Async condition polling | [references/condition-based-waiting.md](references/condition-based-waiting.md) | Load in Step 1 or Step 4 when replacing flaky sleeps with event or condition polling |
| Multi-layer validation guards | [references/defense-in-depth.md](references/defense-in-depth.md) | Load in Step 4 after fixing a root cause to add boundary validation layers |

## Workflow

Bind run-scoped state paths once before Step 1 and keep the same `DBG_RUN_ID` across all steps:

```zsh
DBG_RUN_ID="${DBG_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
DBG_RUN_DIR="${DBG_RUN_DIR:-.agents/state/systematic-debugging/$DBG_RUN_ID}"
mkdir -p "$DBG_RUN_DIR"
```

### Step 1. Root cause investigation

Gather raw evidence before forming fix proposals:

1. **Error inspection.** Read stack traces, exit codes, and logs in full without skipping warnings; record exact error text, failing `file.ext:line`, and initial call site.
2. **Minimal red loop.** Build a fast, deterministic command triggering the exact user symptom (consult `references/reproduction-and-loops.md`). For flaky bugs, amplify triggers (100x loops or concurrency stress) until reproducible above 50%, then prune inputs until every remaining piece is load-bearing. If no automated loop is possible, halt and request environment access or redacted traces instead of guessing.
3. **Change audit and boundary logging.** Run `git diff` against the last known working commit and inspect dependency or config deltas. For multi-layer faults (CI, build scripts, APIs, databases), log inputs, outputs, and env state at each component boundary using platform-native commands (never run macOS `security` or `codesign` on Linux or Windows).
4. **Upstream data flow tracing.** Trace invalid values backward through callers via `references/root-cause-tracing.md`. Never read multi-thousand-line monoliths linearly; locate exact symbol lines first via `grep -n` or `rg -n`, read only targeted slices, and isolate heavy log scans in a delegated subagent writing to `$DBG_RUN_DIR/investigation.md`.

Completion criterion. `$DBG_RUN_DIR/investigation.md` exists on disk with verbatim error text, `file.ext:line`, a confirmed red reproduction command (or documented escalation blocker), recent diff audit, and upstream origin.

### Step 2. Pattern analysis

Analyze why working code succeeds where the target fails:

1. Locate a similar working implementation in the same repository or official documentation and read it completely.
2. Compare working and failing code line by line across arguments, types, lifecycle ordering, environment dependencies, and caller assumptions, recording every concrete discrepancy in `$DBG_RUN_DIR/diff-analysis.md`.

Completion criterion. `$DBG_RUN_DIR/diff-analysis.md` exists on disk listing a verified working reference and concrete line-level differences against the failing code.

### Step 3. Falsifiable hypotheses and isolated probes

Test assumptions one variable at a time:

1. Formulate 3 to 5 distinct, ranked falsifiable hypotheses (`If [cause], changing [variable] will [outcome]`) in `$DBG_RUN_DIR/hypotheses.md` before testing any of them.
2. Probe the lead hypothesis with the smallest isolated check (runtime trace env flag, profiler, REPL, or temporary logs tagged `[DEBUG-probeN]`). Never optimize suspected hotspots or spam unbuffered `stderr` logs inside hot loops before capturing a profiler sample (`sample`, `perf`, or query plan) and a baseline benchmark.
3. If the lead hypothesis fails, revert the probe and test the next ranked hypothesis. In Diagnosis mode, halt once one root cause is confirmed by probe output.

Completion criterion. `$DBG_RUN_DIR/hypotheses.md` exists on disk with 3 to 5 ranked hypotheses and raw probe output confirming one root cause.

### Step 4. Surgical fix, verification, and 3-fix cap (`Remediation` mode only)

Fix strictly at the verified root cause and confirm zero regressions:

1. **Red regression test.** Follow `testing-patterns` to add a failing automated test at the genuine call-site seam (or document the architectural seam limitation if no seam exists).
2. **Minimal root-cause edit.** Change only lines required at the confirmed origin, matching surrounding style without opportunistic refactoring or touching pre-existing dead code. Add multi-layer validation via `references/defense-in-depth.md` when warranted.
3. **Verification and probe cleanup.** Follow `verification-before-completion` to re-run the un-minimized Step 1 reproduction loop, regression test, and full test suite; remove all `[DEBUG-probe` tags and scratch scripts, and record the confirmed root cause in the commit message and `$DBG_RUN_DIR/verification.md`.
4. **3-fix architectural escalation cap.** If fix 1 or fix 2 fails, return to Step 1. If 3 consecutive fixes fail, halt all edits, revert failed attempts, document all 3 failures plus the architectural conflict in `$DBG_RUN_DIR/escalation.md`, and escalate to the user for boundary redesign.

Completion criterion. The regression test, original un-minimized reproduction command, and project test suite exit with status `0`, `grep -rn '\[DEBUG-probe' .` returns zero matches in tracked files, and `$DBG_RUN_DIR/verification.md` (or `$DBG_RUN_DIR/escalation.md` after 3 failed fixes) exists on disk.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| DBG-1 | Symptom patching | Adds retries, sleeps, or null guards without isolating the origin | Masks root causes and creates recurring regressions | Complete Step 1 investigation and trace invalid data upstream |
| DBG-2 | Guessing without repro | Proposes code edits before building a red reproduction loop | Wastes cycles on unverified theories | Build a minimal deterministic red command or halt for access |
| DBG-3 | Single-hypothesis anchor | Tests only the first plausible theory under time pressure | Locks onto confirmation bias | Rank 3 to 5 falsifiable hypotheses before probing |
| DBG-4 | Multi-variable shotgun | Modifies several unrelated variables in one test run | Makes causal attribution impossible | Change one variable per probe and revert refuted probes |
| DBG-5 | Unbounded fix loop | Attempts a fourth patch after three consecutive failures | Piles workarounds onto a broken architecture | Halt at 3 failed fixes, revert, and escalate for redesign |
| DBG-6 | Orphan debug probes | Leaves temporary console logs or throwaway scripts in tracked files | Pollutes production logs and breaks CI | Tag probes `[DEBUG-probeN]` and verify zero `grep` hits in Step 4 |
| DBG-7 | Blind monolith reading | Reads multi-thousand-line files or generated dumps sequentially | Burns context tokens and triggers repeated compaction | Locate exact symbol lines with `grep -n` first and read only bounded slices |
| DBG-8 | Unprofiled hot-path guessing | Optimizes assumed bottlenecks or leaves unbuffered `stderr` logs in loops | Misses true CPU/IO sinks and adds synchronous syscall stalls | Capture a profiler sample (`sample`/`perf`) first and gate trace logs behind an env flag |
| DBG-9 | Corrupted state without writer watchpoint | Traces downstream crashes or deadlocks without isolating what wrote the bad address or register | Wastes turns inspecting innocent consumers while the real writer keeps corrupting state | Instrument a write watchpoint on the corrupted address or field and verify ABI register contracts on the first writer hit |
| DBG-10 | Probe-edit churn | Stacks temporary source `fprintf` edits across repeated rebuild cycles | Wastes build time and risks leaking orphan debug logs into production code | After two failed probe cycles, install one reusable env-gated watchpoint or trace flag instead |
| DBG-11 | State-resetting clamp or lifecycle hook | Re-initializes mutable state inside a recurring clamp, sync, or post-transition hook that runs after mutations | Silently reverts runtime updates back to defaults on the next tick or state transition | Separate one-time initialization on entity or resource switch from idempotent bounds clamping, and assert state persistence across at least two update ticks in tests |
| DBG-12 | Sparse screen-tap proxy for shared state | Samples a few raw screen or local pixels as a shortcut to avoid plumbing an existing smoothed or global scalar binding | Causes tile seams or single-pixel flicker when cameras pan across bright emitters or outliers | Pass the already smoothed scalar or state through an explicit uniform or config binding instead of re-sampling raw local taps |
| DBG-13 | Parallel edit and check race | Runs build, test, or grep commands against a file in the same parallel tool turn as editing that file | Checks execute against pre-edit bytes or fail nondeterministically depending on dispatch order | Finish file edit tool calls first, then run dependent shell checks in the following turn |
| DBG-14 | Silent embedded-script exit code | Treats exit code 0 from an embedded script runner as success even when the runner swallows script exceptions by default | Broken generation or export scripts appear green while emitting stale or missing outputs | Enable the runner strict non-zero exit flag and assert explicit output sentinel lines or file timestamps |
| DBG-15 | Assumed source boundaries | Writes dependent values, offsets, or contracts from estimates instead of reading actual dimensions, bounds, or schemas from the source artifact | Causes silent misalignment, buried elements, or mismatched assumptions while builds remain green | Read exact dimensions, bounds, or schemas directly from the source artifact before authoring dependent values |
| DBG-16 | Outer-only guard on nested async calls | Wraps only an outer entrypoint with a timeout or error guard while inner awaits remain unbounded | Leaves leaf runtime or I/O calls free to hang indefinitely after a partial fix | Trace the full async call chain to leaf boundaries and bound every blocking operation before retesting |
| DBG-17 | Single-runtime optimization benchmark | Measures a speedup on one runtime, engine, or fixture size while callers invoke another runtime or workload shape | Typed-array, I/O, or JIT cost differences invert speedups into hidden regressions | Benchmark before and after on every runtime and representative workload callers invoke before keeping an optimization |

## Boundary isolation

Confine edits strictly to the verified root cause and targeted regression tests. Never execute opportunistic refactoring, restyle untouched functions, or run platform-specific diagnostic commands (`security`, `codesign`, `docker`) on mismatched host OS environments.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Investigation gate | `$DBG_RUN_DIR/investigation.md` captured verbatim errors and a red repro before any code edit |
| Ranked hypotheses | 3 to 5 falsifiable hypotheses recorded and tested one variable at a time |
| Root-cause confinement | Diff touches only the confirmed root cause plus a `testing-patterns` regression test |
| Probe cleanup | `grep -rn '\[DEBUG-probe' .` returns zero matches and temporary scripts removed |
| Escalation cap | Halted, reverted, and documented in `$DBG_RUN_DIR/escalation.md` if 3 fixes fail |
