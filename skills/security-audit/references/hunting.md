# Vulnerability hunting

The parent assigns `planned` ledger units to `general` subagents without combining unrelated boundaries. A unit the budget cannot reach becomes explicitly `deferred` with reason `budget_cannot_reserve_critics_and_validation`.

## Authoritative standards

| Standard | Publishing body | Reference URL | Focus |
|---|---|---|---|
| MITRE ATT&CK Matrix | MITRE Corporation | https://attack.mitre.org/ | Threat actor techniques, tactics, and procedures |
| NIST SP 800-115 | NIST | https://csrc.nist.gov/publications/detail/sp-800-115/final | Technical security testing and vulnerability assessment |
| OWASP WSTG v4.2 | OWASP Foundation | https://owasp.org/www-project-web-security-testing-guide/ | Systematic application security testing workflows |

## Phase 3. Coverage-led hunting waves

Rank units by priority (unauthenticated/lowest-trust surfaces first, high-value boundaries second, prior-run gaps/changed source third, historically productive classes fourth; break ties lexicographically by `coverage_id`). Before launch, mark assigned units `in_progress`, create unique `scratch/` and parent-owned `artifacts/` directories under `$SEC_OUT_DIR/agents/<agent-id>/`, and require one structured JSON result via the subagent interface without editing target source or ledger files.

## Required hunter prompt

Include these nine sections in order:
1. Two-sentence goal stating the hunter checks assigned invariants and returns one JSON object matching the structured-result contract.
2. `architecture.md` verbatim.
3. Assigned `coverage_id` entries, subsystem, boundary, starting paths, and assignment block map from `coverage-ledger.json`.
4. Exact copied blocks from `attack-classes.md` and companion `Core discipline`, subsections, `Universal moves`, and `Validation rules` (ordinary blocks have no companion subsections; never pass names alone).
5. Excluded ordinary and companion blocks with explicit exclusion reasons.
6. The Core hunting method block and Promotion procedure block below verbatim.
7. The Core validation rules block below verbatim.
8. Carried prior same-source confirmed exclusions (fingerprint, title, root cause) plus peer-owned coverage IDs not to duplicate.
9. Unique `scratch`/`artifacts` paths, canonical lowercase `agent_id`, promotion allowlist/byte caps, Structured hunter result block, and `confirmed`/`needs_validation` branches of `report-schema.json` verbatim. Return unexpected boundaries under `uncovered`.

### Core hunting method prompt block

```text
## Defensive vulnerability-finding method

Find source-grounded security invariant failures and the smallest fix within source review and bounded local execution. Do not contact deployed endpoints, provider APIs, registries, identity systems, message brokers, shared services, or other users. Use local dummy data only.

READ THE CODE AT DEPTH through parsing, identity, authorization, normalization, state, derived copies, and sinks across sibling, legacy, batch, retry, cancellation, migration, and error paths.

WORK FROM A CONCRETE INVARIANT:
1. Name the lower-trust principal and starting capability.
2. Name the accepted value, action, state transition, or resource selector.
3. Locate the control that should reject, bind, isolate, limit, or revoke it.
4. Trace the exact source path after that decision.
5. Stop at the smallest affected dummy record, wrong return value, process-integrity effect, or locally observable shared-resource effect.
6. State a source-level change and regression case enforcing the invariant.

DEPTH BOUND: trace only paths reaching the assigned boundary or relied on by its guarantees; settle and record covered/candidate/blocked/uncovered immediately. TEST SAD PATHS AND DISAGREEMENTS (absent, empty, zero, negative, maximum, over-limit, duplicate, mixed encoding, stale, revoked, reordered, concurrent, partially migrated, failed dependency, rollback). Consolidate lexical/structural/logical variants of high/critical root causes inside owned paths without touching peer-owned units.

USE THE NARROWEST LOCAL CHECK INSIDE THE OS-ENFORCED SANDBOX (no external network, empty allowlisted env, read-only target/tools, writes only in scratch, strict CPU/memory/process/disk/wall-clock limits, isolated loopback only for local fixtures). Never install/fetch tools, use real credentials, capture ambient env, or stress availability. Only trusted parent code promotes predeclared scratch-relative files. Missing sandbox/promotion or external facts must return needs_validation with the exact blocker and safe owner-observed check.
```

### Promotion procedure prompt block

```text
Artifact promotion procedure (trusted parent-side code only):
Reference only for you: the parent performs these steps; you never perform them.
Note: descriptor-based promotion requires a trusted external host harness; no bundled CLI script in scripts/ performs this step.

Before execution, the parent retains non-inheritable directory descriptors for scratch/ and artifacts/ plus allowlist and per-file/cumulative byte limits (never passed to sandbox). After sandbox processes exit, parent promotes each allowlisted file separately:
1. Reject absolute, empty, `.`, `..`, or symlink components; walk scratch parent dirs no-follow and open leaf no-follow/nonblocking.
2. fstat regular file, link count == 1, within per-file and cumulative limits; re-check limits while reading and re-fstat after copying.
3. Walk destination parent dirs from artifacts-root descriptor no-follow; create destination leaf exclusively without following links and copy from verified descriptor.
4. Discard symlinks, FIFOs, sockets, devices, directories, hard links, changing files, or oversized files; retain needs_validation with exact promotion blocker if decisive.
```

### Core validation rules prompt block

```text
## Candidate gate

1. Candidates require a complete repository-relative source trace and strongest source-visible control for the claimed root cause.
2. Proposed confirmed records require bounded local observed output, meaningful cross-boundary impact, complete conditions, and no preventing layer.
3. Never inflate a crash into code execution, ordinary work into shared availability, or same-principal actions into privilege gain.
4. Non-source or non-local facts require needs_validation naming exact blockers without severity or speculative completion.
5. Missing best practices without an affected principal/resource or disproved claims are excluded/hardening, never needs_validation.
6. Reuse one source-derived fingerprint matching ^[A-Za-z0-9][A-Za-z0-9._:/@+-]*$ (no line, wave, agent, severity, or verdict).
7. Return empty candidates when nothing passes.
```

## Local validation boundaries

Sandbox allows offline builds, isolated loopback dummy checks, unit/integration tests, small fixtures, sanitizers, bounded fuzzing, deterministic races, local browser/emulator dummy runs, rendered policies, and mocked external calls. Sandbox forbids live traffic, unstarted services, network installs, real secrets/accounts/production data, shared queues/clouds/CI/registries, publishing, stress tests, or extra work beyond the minimum boundary effect.

## Structured hunter result

Return exactly one JSON object with no surrounding prose:

```json
{
  "units": [
    {
      "coverage_id": "one assigned ID",
      "disposition": "covered|candidate|blocked",
      "reviewed_paths": ["repo/relative/path"],
      "checks": [
        {
          "agent_id": "canonical owner of this check",
          "reviewed_paths": ["repo/relative/path owned by this check"],
          "invariant": "specific control checked for this unit",
          "method": "source|local",
          "result": "what source or the bounded check established",
          "artifact": "agents/<agent-id>/artifacts/file for local, null for source"
        }
      ],
      "candidate_fingerprints": [],
      "unresolved": []
    }
  ],
  "candidates": [],
  "hardening": ["concrete non-finding note"],
  "uncovered": [
    {
      "surface": "...", "boundary": "...", "subsystem": "...", "attack_class": "...",
      "starting_paths": ["repo/relative/path"], "reason": "why this needs its own deterministic coverage unit"
    }
  ]
}
```

Candidate entries match `report-schema.json` using `proposed_verdict` (`"confirmed"` requires `fingerprint`, `title`, `description`, `root_cause`, `intended_behavior`, `trace`, `evidence`, `conditions`, target-neutral `execution`, `remediation`, `severity`, `confidence`; `"needs_validation"` requires `fingerprint`, `title`, `description`, `claimed_root_cause`, `trace`, `evidence`, nonempty `blockers`, and applicable `validation_plan`, omitting `severity`, `execution`, `remediation`, `reason`, and `root_cause`).

Enforce these structural unit invariants:
* Every assigned `coverage_id` appears once in `units` (`covered` has owner, paths, checks, no unresolved facts/candidates; `candidate` adds linked fingerprints; `blocked` has unresolved facts without fingerprints).
* All source paths are repository-relative (`entrypoint` -> `propagation` -> `sink`).
* Every check carries its own canonical lowercase `agent_id` and `reviewed_paths` (unit list equals their union); `source` checks set `artifact: null`, while `local` checks point only to parent-promoted files inside `agents/<check.agent_id>/artifacts/`.

## Parent consolidation and coverage-critic waves

Map hunter fields explicitly into ledger and findings records: `disposition` maps to `status`, `checks` maps to `local_checks`, `candidate_fingerprints` maps to `result_fingerprints`, and `proposed_verdict` maps to `verdict`.

Parent validates each unit strictly, rejects unsafe agent IDs or unpromoted artifacts, writes `hardening` notes to `$SEC_OUT_DIR/hardening-notes.json` (never inside `coverage-ledger.json`), reverts malformed results to `planned`, validates the ledger with `node "$SEC_SKILL_DIR/scripts/validate-coverage-ledger.cjs" "$SEC_OUT_DIR/coverage-ledger.json"` before reassigning, and deduplicates candidates by fingerprint and root cause.

After each hunter wave, dispatch one fresh `research` post-wave critic with `architecture.md`, the full ledger, candidate summaries, and prior gap summary expecting JSON `{ "missing_units": [...], "reassign_ids": [...], "resolved_prior_leads": ["fingerprint"], "stop": false }`.

Loop bounds and archival rules:
* Reject out-of-scope proposals, derive canonical IDs, fail on ID collision, and archive replaced terminal states into `attempts` (preserving prior owner, checks, artifacts, fingerprints, unresolved facts, and critic `reassignment_reason`) before incrementing `wave` for a fresh owner with clean live fields.
* Never exceed 3 waves total (`MAX_WAVES = 3`). In `standard`/`deep`, run one final-clean critic once no `planned` units or critic gaps remain; if gaps appear and `wave < 3`, launch the next wave, otherwise mark remaining units `deferred` after Wave 3.
* In `quick`, run one hunter wave plus one final critic; mark new gaps or reassigned units `deferred` (`quick_profile_final_critic`) without a second hunter wave, and mark out-of-scope items `out_of_scope`.
* Reserve budget for remaining hunters, validation reserve, immediate critic, and final-clean critic before each wave; otherwise defer remaining planned units (`budget_cannot_reserve_critics_and_validation`) and follow the incomplete-run rule in `SKILL.md`.
