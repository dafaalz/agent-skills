---
name: verification-before-completion
description: "Use when about to claim work is complete, fixed, or passing, before committing or creating PRs, requiring fresh verification command output before making assertions. Don't use for initial exploratory brainstorming (use brainstorming) or rough drafting phases (verify only before publishing a claim; exploration is exempt until a completion claim is imminent)."
---

# Verification before completion

Execute verification commands and confirm terminal exit codes before asserting completion. Do not assert that code compiles or tests pass without running the relevant command in the active turn.

<HARD-GATE>
Write-Target Boundary. Read verification command output and git state only. Write only to `.agents/state/verification-before-completion/`. Never alter test assertion thresholds, delete failing tests, suppress linter rules to force green output, mock passing states, skip failed steps, or claim completion without a fresh exit-code-0 output in the current turn. Do not state a completion claim until Step 5's verification-receipt.json exists with exit_code 0 in the current turn. Never run destructive git restore on files with unstaged modifications.

When reporting file content in the response, run `shasum -a 256 <path>` first, include the hash and the path adjacent to the pasted content, and paste the file content verbatim from `cat <path>`. Regenerated, paraphrased, or summarized file content without the hash and without the literal `cat` output is treated as unverified. The user or a reviewer can rerun `shasum -a 256 <path>` to confirm the paste matches the disk.

Do not modify any file in the Skill content class (`skills/*/SKILL.md`, `skills/*/references/*.md`) in the same commit as any file in the Validator and test class (`skills/review-a-skill/scripts/`, `skills/*/tests/`, `tests/`, `scripts/verify_skills.py`, `.github/workflows/validate.yml`, `skills/*/fixtures/*.{test,spec}.{ts,js,cjs,mjs}`, or validator scripts `lint*.py`, `validate*`, `verify_*.{py,sh}`, `test_*.py`, `run_receipt.py`, `package_prompt.py`, `audit_response.py`, `report-schema.json`). Separate commits within one branch or pull request are permitted when prerequisite skill cleanups precede stricter validator commits. Validator changes require four conditions, (a) a Conventional Commit subject scoped to validator changes (`chore(validator):` or `[validator]`), (b) positive, negative, and edge self-test fixtures under `skills/review-a-skill/scripts/fixtures/lint/` (flat standalone files or isolated full-skill directories under `fixtures/lint/dirs/<case-name>/`), (c) `python3 skills/review-a-skill/scripts/lint_skill.py --self-test` passing, and (d) `shasum -a 256` of the previous and new linter recorded in the commit message. If any of (a)-(d) is missing, the commit is rejected.

Validator independence requires the pre-commit hook to be wired into git. Before any skill patch, confirm:
`git config --get core.hooksPath | grep -q 'skills/review-a-skill/scripts'`
If unconfigured, run `git config core.hooksPath "$(pwd)/skills/review-a-skill/scripts"` before continuing.
</HARD-GATE>

## Modes

Select a verification mode before Step 1:
- Scoped turn verification (default). Run Steps 1 through 6 to verify the specific command output and echo receipt for the current task before responding to the user.
- Pre-release gate. Run Steps 1 through 10 in full, including adversarial falsification, git safety, scoped linting, and performance gates before committing or submitting a pull request.

## Reference quick routing

| Target scope | Resource file | Load trigger |
| --- | --- | --- |
| Trusted receipt executor | `scripts/run_receipt.py` | Execute in Steps 5 and 6 to bind command exit codes and hashes to disk |
| Lighthouse performance budget | [references/lighthouse-ci.md](references/lighthouse-ci.md) | Load in Step 10 when Lighthouse CI or automated web vitals gates are configured |

## Boundary isolation

Verification evaluates execution state and test outcomes only. Never alter test assertion thresholds, delete failing tests, or mock passing states to bypass verification gates.

## Workflow

Follow these steps in sequence:

### Step 1. Command identification

Identify the deterministic command that validates the exact claim, including test runners, linters, and type checkers. When reviewing a delegated worker handoff that omits exact command output, list the workspace root directories first to discover available verification scripts, test suites, and execution logs before concluding checks are unavailable. For slides, PDFs, or styled UI, automated build, lint, or static layout metrics never verify rendered appearance; select the target renderer or exporter CLI (`soffice`, `pdftoppm`, presentation exporter CLI, or target browser), inspect the rendered screenshots directly, and declare the UI unverified or not ready to ship when those artifacts cannot be inspected.

Completion criterion. An exact terminal command selected that directly inspects the modified code or behavior.

### Step 2. Fresh command execution

Execute the verification command in full without relying on cached logs or previous runs. Do not replace executable test or build commands with manual code inspection or mental execution when a runner is available, including when reviewing or rejecting a delegated worker completion claim.

Completion criterion. Fresh command execution output captured in the current turn.

### Step 3. Output inspection and exit code triage

Read the full terminal output, verify exit code 0, and confirm zero errors or failures.

Completion criterion. Terminal output confirms zero failing assertions, zero type errors, and zero unhandled exceptions.

### Step 4. Git diff and repository safety gate

Inspect working tree status and diffs. Confirm no core documentation files were inadvertently deleted and untracked artifacts are cleaned up. If in Pre-release gate mode for a pull request, verify that run-scoped `.agents/state/pull-request/<run-id>/pr-body.md` (`$PR_RUN_DIR/pr-body.md`) exists and is consistent with the verified diff.

Completion criterion. `git status --short` confirms all touched files are intentional, with zero unwanted file deletions or orphan scratch files.

### Step 5. Execution-bound receipt recording

Execute verification commands strictly through the trusted executor wrapper to bind receipts directly to subprocess execution (when verifying all repository skills via `lint_skill.py --all --json`, refresh `line-counts.txt` first):

```bash
wc -l skills/*/SKILL.md > .agents/state/verification-before-completion/line-counts.txt
python3 skills/verification-before-completion/scripts/run_receipt.py \
  --command "$CMD" \
  --claim "$CLAIM"
```

The executor runs the command, captures raw stdout and stderr to disk, computes cryptographic digests (`stdout_sha256`, `stderr_sha256`), captures git commit and tree SHAs, records ISO8601 timestamps, rejects dummy commands (`true`, `:`, `exit 0`), and writes `.agents/state/verification-before-completion/verification-receipt.json` and `receipt-hash.txt`.

Completion criterion. `.agents/state/verification-before-completion/verification-receipt.json` exists on disk with fields `claim`, `command`, `argv`, `cwd`, `git_commit`, `git_tree`, `start_time_iso8601`, `end_time_iso8601`, `exit_code` (0), `stdout_sha256`, `stderr_sha256`, `test_count_passed` (integer), and `test_count_failed` (0), with authoritative sha256 recorded in `.agents/state/verification-before-completion/receipt-hash.txt`.

### Step 6. Receipt echo verification

Before emitting any completion claim to the user, verify the claim against disk state:
1. Run `python3 skills/verification-before-completion/scripts/run_receipt.py --verify`.
2. Confirm the command exits with code 0, confirming receipt hash matches `receipt-hash.txt`, exit code is 0, stdout digest matches captured stdout, and command is not a dummy no-op.
3. Read the receipt with `cat .agents/state/verification-before-completion/verification-receipt.json` and quote the `claim`, `command`, `exit_code`, and `stdout_sha256` fields verbatim inside a fenced text code block in the response.
4. The response text must contain the exact strings from the receipt, character for character. Paraphrase, summary, or restatement in different words fails this step.
5. If the receipt does not exist on disk, or if `--verify` fails, halt and do not emit the completion claim.

Completion criterion. `python3 skills/verification-before-completion/scripts/run_receipt.py --verify` exits with status code 0, the response contains a fenced text code block with receipt fields verbatim, and the `shasum -a 256` output matches `.agents/state/verification-before-completion/receipt-hash.txt`. In Scoped turn verification mode, stop here.

### Step 7. Adversarial falsification gate

Before asserting completion on non-trivial logic, schema migrations, security boundaries, or multi-file refactoring, execute an adversarial falsification check:
1. Identify the core invariant that must hold true.
2. Formulate a disproof hypothesis under boundary inputs or concurrent states.
3. Run a targeted negative test case or invalid payload.
4. Record results in `.agents/state/verification-before-completion/falsification.json`.

Completion criterion. `.agents/state/verification-before-completion/falsification.json` exists on disk with fields `invariant`, `disproof_hypothesis`, `test_command`, `test_exit_code`, `observed_result`, and `graceful_failure_confirmed`.

### Step 8. Git state and documentation preservation gate

Run these git checks before completing pre-release verification:
1. Execute `git status --short` and record output to `.agents/state/verification-before-completion/git-state.txt`.
2. Inspect deleted files marked with `D`. Core files must never be deleted without an explicit user prompt. Protected files include `CODEBASE.md`, `AGENTS.md`, `CLAUDE.md`, `README.md`, and `.env.example`.
3. If any protected file was deleted inadvertently, notify the user with recovery options:
   - `git restore --source=HEAD --staged --worktree -- <file>`
   - `git show HEAD:<file> > <file>`
   Do not run any restore command without explicit user selection.

Completion criterion. `.agents/state/verification-before-completion/git-state.txt` exists on disk with git status recorded, protected files preserved, and any recovery plan approved.

### Step 9. Scoped linter gate

Run configured linters strictly against modified files identified via `git diff --name-only`:
1. Check project manifests and toolchains (`package.json`, `composer.json`, `pyproject.toml`, repository `skills/review-a-skill/scripts/`) for active linters (`eslint`, `biome`, `prettier`, `pint`, `phpstan`, `ruff`, `lint_skill.py`, `lint_code.py`).
2. Run linters against touched files only. If no linter is configured for those file types, record status as `none configured`.
3. Write results to `.agents/state/verification-before-completion/linter.json`.

Completion criterion. `.agents/state/verification-before-completion/linter.json` exists on disk with records for all modified files showing exit code 0 or status `none configured`.

### Step 10. Automated performance gate

Applies conditionally when the repository configures Lighthouse CI or automated benchmarks. Consult `references/lighthouse-ci.md` for execution setup and record `perf_gate` (`passed` or `skipped`) plus exit code to `.agents/state/verification-before-completion/perf-gate.json`.

Completion criterion. `.agents/state/verification-before-completion/perf-gate.json` records `perf_gate: passed` with exit code 0 or `perf_gate: skipped`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
|---|---|---|---|---|
| VC-1 | Assumed test pass | Claiming tests pass without running them this turn | Cached or hallucinated output | Run the test command in the current turn; capture exit code |
| VC-2 | Extrapolated lint | Assuming linter passes because tests pass | Different tool, different failure surface | Run the linter separately; capture exit code |
| VC-3 | Lint-as-build | Claiming build success from lint success | Lint does not compile | Run the build; capture exit code 0 |
| VC-4 | Assumed fix | Claiming a bug is fixed because code changed | Change without test of original symptom | Write and run the failing-then-passing test |
| VC-5 | Single-pass regression | Claiming regression coverage after one green run | Test may pass for wrong reason | Perform red-green cycle; revert, observe red, restore, observe green |
| VC-6 | Agent self-report | Forwarding subagent "success" without inspecting repository evidence | Subagent may fail silently or omit broken checks | List the workspace root to locate related source, test, and execution records, inspect them directly, and run the relevant verification command yourself instead of forwarding the summary note or asking the user to run tests |
| VC-7 | Passing-test completion | Claiming requirements met because tests pass | Tests may not cover the requirement | Re-read the plan or issue; verify each item with evidence |
| VC-8 | Happy-path falsification | Claiming invariant holds after only positive test | Boundary cases untested | Run the negative test case |
| VC-9 | Headless-as-interactive | Claiming a GUI, audio, or native desktop bridge works from headless tests or static previews alone | Real presentation, audio output, and host bridges stay unexecuted | Run a verification check against the live interactive surface before claiming completion |
| VC-10 | Proxy-renderer verification | Claiming slide, PDF, or font layout passes from XML bounds, OS thumbnailers (`qlmanage`), or custom HTML approximations | Proxy engines substitute fallback fonts and different line-wrapping metrics, hiding text drift and orphan wraps | Render and inspect output from the target viewer or exporter CLI, or report layout as unverified and request a target-engine export when unavailable |
| VC-11 | Pre-stage or aggregate visual check | Declaring a visual transform, post-processing pass, or layout fix verified using only aggregate frame statistics or captures taken before the final presentation stage | Summary metrics pass even when elements drift outside containers or when pre-stage captures match bit-for-bit without executing the final pass | Capture the final presented output stage, verify a measurable diff against the baseline when testing effects, and inspect the rendered image visually for layout alignment |
| VC-12 | Low-res-only interactive verification | Verifies real-time rendering, shaders, or high-frequency UI redraws only at small window sizes without measuring frame time at HiDPI or fullscreen scale | Per-pixel loops and uncached vector redraws appear healthy at 720p while dropping below interactive frame budgets on 2x HiDPI displays | Measure frame time in ms per frame or FPS at target HiDPI or fullscreen resolution before claiming real-time rendering work complete, and bound per-pixel or draw-list work |
| VC-13 | Single-regime or bypass blindspot | Validates scale, lighting, theme, or threshold changes only on the edited happy-path preset while leaving bypass, preview, or opposite-extreme regimes untested | Bypass paths and opposite dynamic-range poles silently blow out, crush, or trigger false rejections even when the primary preset passes | Test every bypass or fallback consumer and verify both opposing extremes of the input range and worst-case active load before claiming completion |
| VC-14 | Cross-pose or mismatched-state comparison | Compares performance, draw-call, or visual metrics captured across different poses, viewports, or active workload states | Differences in culling or framing mask regressions or create phantom improvements | Hold pose, viewport, resolution, and workload identical when comparing before/after or A/B regimes |
| VC-15 | Misattributed or omitted evidence artifact | Cites a cached output file, guesses JSON schema keys instead of inspecting the live payload, or omits a claimed capture from the review evidence | False passes slip through while reviewers cannot verify the claimed target artifact | Resolve exact output paths and keys from the current run log and verify every cited artifact exists and matches before reporting |
| VC-16 | Metric-only visual pass | Declares visual tests passing from numeric logs or wires custom generated media, binary assets, or schema contracts without inspecting the raw artifact first | Accepts black frames, pole-blocked subjects, distorted textures, or malformed custom outputs as passing | Open every captured visual artifact and custom generated media, binary, or schema output before wiring or reporting, and reject if any defect is visible |
| VC-17 | Contended or throttled gate commit | Accepts a timing or frame-budget run under background load, battery throttling, thermal clamping, or refresh-rate caps | Seals unverified regressions or triggers needless downgrades from hardware-clamped runs | Check host load and power state first, then re-run uncontended or mark the metric provisional before committing |
| VC-18 | Syntax-only config verification | Claims a configuration or policy change takes effect after verifying syntax or serialization only | Valid syntax can still fail schema validation, be ignored, or fall back to an unsafe default in the consuming runtime | Verify the consuming runtime accepts the edited key and value without warnings or fallbacks via a live invocation or its validation code |
| VC-19 | Implicit-default blindspot | Treats an omitted configuration key as proof that a limit, cleanup, or side effect is disabled | Runtimes routinely enforce active defaults when keys are absent from user config files | Verify effective default behavior from runtime source, official documentation, or observed execution before declaring an omitted key safe |
| VC-20 | Sub-threshold observation window | Uses historical observations younger than the claimed threshold to prove long-term threshold or cap safety | Surviving data shorter than the target window cannot disprove expiry, pruning, or count limits beyond the observed horizon | Measure observation age against the claimed threshold and environment start date, and label unreached horizons unproven unless backed by runtime logic |
| VC-21 | Global-only policy audit | Edits or audits global user or system settings without checking higher-precedence local or scoped overrides | Project, environment, or local overrides silently shadow global values and break the claimed guarantee | Scan every active override scope for conflicting keys before declaring a global policy enforced |
| VC-22 | Zero-target checker pass | Accepts an exit-code-0 check whose config, path, or filter matched zero files or skipped every referenced project | Empty suites, wrong globs, or solution-style configs report green in milliseconds without checking code | Verify matched file or test counts or pass the project-graph flag (such as `-b`) and fail when zero targets run |
| VC-23 | Unexercised mode or consumer | Certifies a change using a build mode, harness, or consumer that never executes the modified lifecycle or output | Reports green while hiding mode-specific teardown bugs or unused asset and schema outputs | Verify in every mode that triggers the changed path and confirm a live consumer reads the asserted output, labeling unproven paths explicitly |
| RP-1 | Should-work | "Should work now" | Confidence without evidence | Run the verification command directly |
| RP-2 | Confidence-as-evidence | "I'm confident it passes now" | Confidence is not evidence | Run and capture exit code |
| RP-3 | One-time exception | "Just this once without checks" | Exceptions become the norm | Zero exceptions; always run the command |
| RP-4 | Lint-as-build | "Linter passed so build succeeds" | Linter is not a compiler | Run build separately |
| RP-5 | Agent self-report | "Agent said success" | Subagents report optimistically | Inspect `git diff` independently |
| RP-6 | Fatigue | "I'm tired so skip verification" | Fatigue does not excuse verification | Run the verification command |
| RP-7 | Partial-check | "Partial check is enough" | Partial check proves nothing about the rest | Run the full command |
| RP-8 | Semantic evasion | "Different words so rule does not apply" | Procedural invariants cover all claims | Apply rule to all completion claims |
| RP-9 | Impossibility assumption | "Edge case is impossible" | Boundary cases are the bug source | Run the negative test case |

## Red flags and key patterns

### Red flags
- RF-1. Using "should", "probably", or "seems to".
- RF-2. Expressing satisfaction before verification ("Great!", "Perfect!", "Done!").
- RF-3. Preparing to commit, push, or open a PR without running tests.
- RF-4. Trusting agent success reports without inspecting diffs.
- RF-5. Relying on partial verification.
- RF-6. Any wording implying success without having run verification.

### Key patterns
- KP-1. Tests. Execute the test command and verify clean output before reporting passing status.
- KP-2. Regression tests. Perform red-green TDD cycle verifying failure before fix.
- KP-3. Build. Verify compiler exit code 0 before asserting build success.
- KP-4. Requirements. Verify each item against an itemized checklist with command evidence.
- KP-5. Agent delegation. Inspect git diff directly when subagents report completion.

## Quick audit checklist

| Check | Passing condition |
|---|---|
| Fresh command output | Direct terminal execution output captured in active turn |
| Zero failures | Exit code 0 with zero test failures or type errors |
| Repository safety | Git working tree clean and protected documentation files intact |
| Scoped linting | Modified files pass configured linters with zero errors |
| Factual claims | Completion claim cites exact commands and passing counts |
| Adversarial check | Negative boundary test confirms invariant holds without silent failure |
| Receipt echo verified | Response text character-for-character quotes disk receipt |
