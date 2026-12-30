---
name: skill-testing
description: Use when empirically benchmarking, A/B testing, stress-testing against golden references, and refining agent skills via blinded multi-scenario subagent execution and pre-flight verification. Don't use for static linting (use review-a-skill), application code test suites (use testing-patterns), or single-agent drafting (use writing-for-agents).
---

# Empirical skill testing arena

Benchmark candidate skill instructions against baselines using wave-throttled subagents, deterministic pre-flight verifiers, and slot-blinded pairwise evaluation.

<HARD-GATE>
Write-Target Boundary. Confine all test runs, subagent outputs, and run state strictly to `scratch/arena-$ST_RUN_ID/` and `.agents/state/skill-testing/runs/$ST_RUN_ID/`. Never mutate tracked skill files or repository source code during benchmarking. Apply target skill patches only after evaluation confirms a winner, backup snapshot exists, and post-patch lint plus regression checks pass.
</HARD-GATE>

## Modes

Declare the active operating mode before Step 1:
- **`benchmark` (default).** Execute Steps 1 through 4 across three stress scenarios with blinded pairwise evaluation.
- **`scenario-authoring`.** Execute Steps 1 and 2 only, emit `test-plan.md` inside the run directory, and halt.
- **`advisor-assisted`.** Run a pre-arena Web Advisor critique on Candidate B in Step 1 and a position-swapped LLM-as-a-Judge pass alongside human review in Step 4.

## Reference quick routing

| Arena phase | Reference module | Load trigger |
|---|---|---|
| Scenario and adapter specs | [references/scenario-generator.md](references/scenario-generator.md) | Load in Step 1 and Step 2 for `ui` (`.html <= 150L`), `backend` (`.ts`/`.py <= 200L`), and `writing` (`.md <= 900w`) adapters |
| Wave dispatch and pre-flight | [references/arena-orchestration.md](references/arena-orchestration.md) | Load in Step 3 for anonymized paths, wave throttling, text fallback, and domain verifiers |
| Judging, grafting, and regression | [references/evaluation-and-grafting.md](references/evaluation-and-grafting.md) | Load in Step 1 (`advisor-assisted`) and Step 4 for position-swapped judging and differential grafting |

## Execution invariants

1. **Run-scoped state isolation.** Bind `ST_RUN_ID` (`YYYYMMDD-HHMMSS-<4hex>`) and write state strictly under `.agents/state/skill-testing/runs/$ST_RUN_ID/`.
2. **Write-capable subagent dispatch.** Dispatch write-enabled workers (never read-only `research`) and require full artifact emission in response text as fallback if disk write fails.
3. **Wave-throttled bounded concurrency.** Run six subagents in two waves of three (`WAVE_SIZE=3`, or `2` on Tier 1 keys) with `1500ms` inter-wave jitter, `thinking_budget <= 8192`, and `MAX_RETRIES=2` exponential backoff (`2s`, `4s`). Proceed on partial quorum when at least 2 of 3 pairs pass pre-flight.
4. **Tiered empirical grounding.** Back Candidate B edits with at least three external URLs for public standards or three repository `file.ext:line` traces for internal harness skills.
5. **Character-identical prompts and slot blinding.** Feed identical master prompts to Candidates A and B, mapping them randomly to `slot_x` and `slot_y` in `blind-key.json` until verdicts lock.
6. **Budget and snapshot safety.** Enforce `<= 250` lines on patched `SKILL.md`, snapshot `SKILL.md.bak`, run `lint_skill.py --strict`, and replay the top-risk historical prompt from `.agents/state/skill-testing/golden-regressions/`.

## Workflow

Bind deterministic paths and linter root before Step 1:

```zsh
ST_RUN_ID="${ST_RUN_ID:-$(date -u +%Y%m%d-%H%M%S)-$(openssl rand -hex 2)}"
ST_RUN_DIR=".agents/state/skill-testing/runs/$ST_RUN_ID"
ST_SCRATCH_DIR="scratch/arena-$ST_RUN_ID"
mkdir -p "$ST_RUN_DIR" "$ST_SCRATCH_DIR" .agents/state/skill-testing/golden-regressions
for root in .agents/skills "$HOME/.agents/skills" "$HOME/.gemini/config/skills" "$HOME/.config/agents/skills" skills; do
  if [ -f "$root/review-a-skill/scripts/lint_skill.py" ]; then
    LINT_SCRIPT="$root/review-a-skill/scripts/lint_skill.py"
    break
  fi
done
```

### Step 1. Target ingestion, calibration, and hypothesis

Read target `SKILL.md` and required references, record `shasum -a 256` as `candidate_a_hash`, select domain adapter (`ui`, `backend`, or `writing`) plus extension, deconstruct any golden reference via `references/scenario-generator.md`, collect at least three grounding citations, and formulate Candidate B's unified diff. In `advisor-assisted` mode, run the pre-arena Web Advisor critique from `references/evaluation-and-grafting.md`.

Completion criterion. `$ST_RUN_DIR/scope.json` exists on disk with `run_id`, `target_skill`, `domain_adapter`, `artifact_ext`, `candidate_a_hash`, `candidate_b_diff`, `mode`, and at least three `grounding_citations`.

### Step 2. Three-scenario matrix generation

Author three contrasting master prompts via `references/scenario-generator.md` covering utility and integrity (Scenario 1), dynamic state or interaction (Scenario 2), and edge-case resilience (Scenario 3) within adapter size caps. Randomize `slot_x` and `slot_y` assignments into `$ST_RUN_DIR/blind-key.json`. Halt here in `scenario-authoring` mode.

Completion criterion. `$ST_RUN_DIR/test-plan.md` and `$ST_RUN_DIR/blind-key.json` exist on disk with three identical master prompts and randomized slot mappings.

### Step 3. Wave-throttled execution and pre-flight verification

Dispatch anonymized outputs `s1_slot_x.<ext>` through `s3_slot_y.<ext>` under `$ST_SCRATCH_DIR/` per `references/arena-orchestration.md` in Wave 1 (`S1-X`, `S1-Y`, `S2-X`), `1500ms` pause, then Wave 2 (`S2-Y`, `S3-X`, `S3-Y`). Materialize fenced fallback text if disk write was omitted, retry timeouts or HTTP 429 up to `MAX_RETRIES=2`, and run the domain pre-flight verifier (mark 1 permanent failure `SKIPPED_QUORUM` when at least 2 pairs pass).

Completion criterion. `$ST_SCRATCH_DIR/verification.json` records `PASS` for at least 2 complete scenario pairs (4 to 6 files) with zero syntax or import errors.

### Step 4. Blinded evaluation, grafting, and regression gate

Present anonymized `slot_x` and `slot_y` artifacts with clickable `file://` links. In `advisor-assisted` mode, run position-swapped judging (`(X, Y)` and `(Y, X)`) per `references/evaluation-and-grafting.md`. Unblind `blind-key.json` only after verdicts lock, extract clean differential clauses, snapshot `$ST_RUN_DIR/SKILL.md.bak`, apply approved diffs, verify `python3 "$LINT_SCRIPT" --strict "skills/$target"` and `awk 'END{exit (NR>250)}' "skills/$target/SKILL.md"`, and archive winning prompts to `.agents/state/skill-testing/golden-regressions/`.

Completion criterion. `$ST_RUN_DIR/evaluation-result.json` records unblinded verdicts, passing `lint_skill.py --strict` exit `0`, line count `<= 250`, and final decision (`iterate` or `committed`).

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| ST-1 | Read-only worker dispatch | Launches `research` subagents to write benchmark files | Causes write deadlocks and wasted retry loops | Dispatch write-capable workers with response-text fallback |
| ST-2 | Singleton state collision | Writes `scope.json` to an unversioned shared path | Contaminates parallel arena runs | Scope all run state under `runs/$ST_RUN_ID/` |
| ST-3 | Unblinded fixed slots | Places Candidate A and B in fixed columns | Triggers position and confirmation bias | Randomize `slot_x` and `slot_y` in `blind-key.json` |
| ST-4 | Unthrottled 6-way burst | Fires 6 extended-thinking agents simultaneously at start | Triggers HTTP 429 cascades on Tier 1 and Tier 2 keys | Dispatch two waves of 3 with backoff and quorum |
| ST-5 | HTML-locked verification | Checks CDN tags on `.ts`, `.py`, or `.md` artifacts | Misses runtime and prose defects outside UI | Route verification through `ui`, `backend`, and `writing` adapters |
| ST-6 | Unpinned `@latest` CDNs | Loads mutable package tags inside UI sandboxes | Breaks longitudinal reproducibility | Pin exact immutable CDN versions |
| ST-7 | Unverified patch commit | Applies diffs without snapshot, lint, or regression check | Introduces silent routing or budget regressions | Snapshot `.bak`, run `lint_skill.py --strict` and `awk`, update golden regressions |
| ST-8 | Host-context leakage | Runs benchmarks under the default user home directory where global rules and installed skill registries auto-load | Contaminates both arms with live host instructions and lets evaluated agents read host repositories | Isolate each run in a `0700` temporary home copying only minimal auth metadata, strip host repository paths from prompts, and reject runs that access host roots |
| ST-9 | Unbalanced arm attrition | Drops failed infrastructure runs from comparison arms unequally before computing all-pass rates | Biases multi-run reliability metrics mathematically in favor of the arm with fewer completed runs | Fail closed whenever arm sample counts diverge or fall below the minimum required repetitions |
| ST-10 | Buffered timeout and orphan children | Captures subprocess timeouts through in-memory pipes and terminates only the parent process ID | Drops partial trace logs on timeout and stalls runners behind orphaned child processes holding open descriptors | Stream stdout and stderr directly to disk files and terminate the full process group on timeout |
| ST-11 | Prompt-echo error misclassification | Scans raw stderr containing echoed task prompts for quota or authorization keywords | Triggers false circuit-breaker halts whenever prompt content quotes error terms | Strip echoed prompt wrapper blocks before classifying backend error text |
| ST-12 | Overbroad sandbox permissions | Grants wildcard read permissions to bypass headless prompts on sensitive fixture files | Exposes host repositories and post-run hidden grading files to the evaluated agent | Scope permission allow-rules strictly to the active sandbox directory and treat denied secret files as platform boundaries |

## Boundary isolation

Confine benchmark outputs and evaluations strictly to `$ST_RUN_DIR` and `$ST_SCRATCH_DIR`. Never mutate tracked skills or application source during evaluation; patch target skills only after blinded verdicts pass and snapshot backups exist.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Run isolation | All state under `$ST_RUN_DIR` and artifacts under `$ST_SCRATCH_DIR` |
| Concurrency and adapters | Two waves of 3 (`thinking_budget <= 8192`, `MAX_RETRIES=2`) with domain verifier |
| Blinding and grounding | `blind-key.json` randomized; at least 3 grounding citations recorded |
| Post-patch safety | `SKILL.md.bak` saved, `lint_skill.py --strict` exits `0`, and `<= 250` lines verified |
