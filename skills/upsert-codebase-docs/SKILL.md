---
name: upsert-codebase-docs
description: Use when creating or updating AGENTS.md, CODEBASE.md, and GLOSSARY.md documentation files for a project, auditing documentation drift against git changes, or bootstrapping agent instructions for new repositories. Don't use for writing user guides (use technical-writing), product changelogs, or external API documentation (use technical-writing).
---

# Upsert codebase docs

Create and maintain concise operational documentation files (`AGENTS.md`, `CODEBASE.md`, `GLOSSARY.md`) anchored to live repository symbols and manifests.

<HARD-GATE>
Write-Target Boundary. Declare `UCD_RUN_ID` before Step 1 and store run artifacts and backups under `$UCD_RUN_DIR` (defaulting to `.agents/state/upsert-codebase-docs/$UCD_RUN_ID`). Modify only topology-approved documentation files (`AGENTS.md`, `CLAUDE.md`, `CODEBASE.md`, `GLOSSARY.md`, `.agents/references/*.md`, and scoped subdirectory `AGENTS.md`/`CODEBASE.md` listed in `$UCD_RUN_DIR/topology.json` under `backend/`, `frontend/`, `client/`, or `packages/*/`). Never edit application source code, configuration files, test suites, or database migrations. Before overwriting any existing documentation file, back it up under `$UCD_RUN_DIR/backups/<rel_flat>.<timestamp>.bak` and obtain user confirmation.
Secret-Exposure Boundary. Never read `.env` directly inside LLM context. Consume only allowlisted enum values from `env_drivers` (and `env_source`) emitted into `$UCD_RUN_DIR/topology.json` by `scripts/scan-topology.sh` (`scripts/scan_topology.py`). Never copy passwords, tokens, API keys, private hostnames, or raw `.env`/`.npmrc` lines into `AGENTS.md`, `CODEBASE.md`, `GLOSSARY.md`, or `$UCD_RUN_DIR/`.
CLAUDE.md Single-Source Contract. Keep `AGENTS.md` as the single source of truth; when `CLAUDE.md` is needed, maintain it strictly as a symlink or minimal pointer referencing `AGENTS.md` instead of duplicating rules.
</HARD-GATE>

## Modes

Declare the active operating mode before Step 1:
- **Mode 1, Greenfield bootstrap.** Target documentation files do not exist yet. Run Steps 1 through 6 sequentially.
- **Mode 2, Incremental drift synchronization.** Target documentation files already exist. Run Steps 1 through 6 with Step 2 contradiction audit, Step 3 backup snapshots, preservation of custom rules, and Step 6 `diff -u` verification.
- **Mode 3, Dry-run drift audit.** Run Steps 1, 2, and 6 read-only, emitting `$UCD_RUN_DIR/contradiction-audit.md` and `$UCD_RUN_DIR/drift-report.md` without modifying documentation files on disk.

## Reference quick routing

| Documentation task | Reference module | Load trigger |
|---|---|---|
| Repository shape classification | [references/topology-detection.md](references/topology-detection.md) | Load in Step 1 alongside `scripts/scan-topology.sh` |
| Framework and tooling discovery | [references/stack-profilers.md](references/stack-profilers.md) | Load in Step 1 when parsing manifests, drivers, and test runners |
| Drift signals and claim audit | [references/drift-heuristics.md](references/drift-heuristics.md) | Load in Step 2 (Modes 2 and 3) to audit inherited claims and staleness |
| `AGENTS.md` schema and rules | [references/agents-standard.md](references/agents-standard.md) | Load in Step 4 to enforce 150-line budget and positive rule framing |
| `CODEBASE.md` layout and pointers | [references/codebase-standard.md](references/codebase-standard.md) | Load in Step 5 to enforce 250-line budget, auto blocks, and pointer files |

## Principles and constraints

1. **Budget limits.** Keep `AGENTS.md` at most 150 lines and `CODEBASE.md` at most 250 lines.
2. **Progressive disclosure.** Move subsystem specs exceeding 30 lines into `.agents/references/` instead of bloating root docs.
3. **Ubiquitous language.** Record canonical domain terms in `GLOSSARY.md` to eliminate synonym drift.
4. **Anti-slop and punctuation.** Omit em dashes, en dashes, and spaced hyphens; restrict colons to lists, tables, and code blocks; pair every prohibition with an immediate positive action.

## Workflow

Bind run-scoped state paths and topology script root once before Step 1:

```zsh
UCD_SKILL_DIR="${UCD_SKILL_DIR:-skills/upsert-codebase-docs}"
UCD_SCAN_SCRIPT="$UCD_SKILL_DIR/scripts/scan-topology.sh"
UCD_RUN_ID="${UCD_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
UCD_RUN_DIR="${UCD_RUN_DIR:-.agents/state/upsert-codebase-docs/$UCD_RUN_ID}"
mkdir -p "$UCD_RUN_DIR/backups"
```

### Step 1. Workspace topology and stack profiling

Run `bash "$UCD_SCAN_SCRIPT" . > "$UCD_RUN_DIR/topology.json"`, classify the project (`single-root`, `multi-tier-decoupled`, `desktop-hybrid`, or `monorepo-workspace`) via `references/topology-detection.md`, and inspect manifests, `runtime_dotfiles` (`.tool-versions`, `.nvmrc`, `.node-version`, `.python-version`, `mise.toml`, sanitized `.npmrc` registries), and `env_drivers` via `references/stack-profilers.md` without opening `.env` directly.

Completion criterion. `python3 -m json.tool "$UCD_RUN_DIR/topology.json" >/dev/null` exits with status `0` and records `topology`, `manifests`, `runtime_versions`, `runtime_dotfiles`, `env_source`, `env_drivers`, and clean relative paths in `recommended_targets`.

### Step 2. Mode selection and contradiction audit

Confirm active mode and persist it to `$UCD_RUN_DIR/mode-plan.json`:
1. In Mode 2 or Mode 3, check every behavioral claim in existing target docs (concurrency, allocation, flags, verification commands) against live code in actual source and test directories (`src/`, `app/`, `skills/`, `scripts/`, `tests/`, or sub-app roots). Record `CONFIRMED` or `CONTRADICTED` with `file.ext:line` proof in `$UCD_RUN_DIR/contradiction-audit.md` per `references/drift-heuristics.md`.
2. Inspect migrations, routes, dependencies, and verification staleness (> 4 weeks); in Mode 3 emit `$UCD_RUN_DIR/drift-report.md` and skip to Step 6.

Completion criterion. `python3 -m json.tool "$UCD_RUN_DIR/mode-plan.json" >/dev/null` exits with status `0`, and in Mode 2 or Mode 3 `$UCD_RUN_DIR/contradiction-audit.md` records `CONFIRMED` or `CONTRADICTED` evidence for every inherited claim.

### Step 3. User alignment and backup gate (`Mode 1` and `Mode 2` only)

Copy every existing target file (including `CLAUDE.md`, `.agents/references/*.md`, and subdirectory `AGENTS.md`/`CODEBASE.md`) to `$UCD_RUN_DIR/backups/<rel_flat>.<timestamp>.bak` (replacing `/` with `__`), present detected stack, contradiction audit mismatches, and proposed updates, and wait for explicit user approval.

Completion criterion. User approves the discovery brief and `$UCD_RUN_DIR/backups/` contains collision-free snapshots of all pre-existing targets.

### Step 4. Drafting `AGENTS.md` (`Mode 1` and `Mode 2` only)

Author or update each target `AGENTS.md` strictly within 150 lines per `references/agents-standard.md`, preserving custom developer rules in Mode 2, keeping `CLAUDE.md` as a symlink or minimal pointer to `AGENTS.md`, and extracting overflow sections (> 150 lines) into `.agents/references/`.

Completion criterion. Every target `AGENTS.md` exists on disk with verified commands, positive rule framing, and `awk 'END{exit (NR>150)}' "$target_agents"` exits with status `0`.

### Step 5. Drafting `CODEBASE.md` and `GLOSSARY.md` (`Mode 1` and `Mode 2` only)

Author or update each target `CODEBASE.md` within 250 lines per `references/codebase-standard.md`, refreshing content inside `<!-- BEGIN AUTO GENERATED: <SECTION> -->` and `<!-- END AUTO GENERATED: <SECTION> -->` delimiters, correcting any `CONTRADICTED` claim logged in Step 2, moving subsystems (> 30 lines) to `.agents/references/<domain>.md`, and updating `GLOSSARY.md`.

Completion criterion. Every target `CODEBASE.md` exists on disk with refreshed staleness date, bounded auto blocks, and `awk 'END{exit (NR>250)}' "$target_codebase"` exits with status `0`.

### Step 6. Verification, diff audit, and gate testing

Validate line budgets, backup diffs, and documented shell gates:
1. Check every existing target `AGENTS.md` with `awk 'END{exit (NR>150)}'` and every existing target `CODEBASE.md` with `awk 'END{exit (NR>250)}'`, logging line counts into `$UCD_RUN_DIR/verification.txt` (in Mode 3 include `$UCD_RUN_DIR/drift-report.md` status).
2. In Mode 2, capture `diff -u` against each Step 3 backup into `$UCD_RUN_DIR/` (exit `0` or `1`, fail on `> 1`) so line-budget trimming drops zero invariants, caveats, or relocations.
3. Verify every documented path exists (`test -e`, using `test -d` for trailing `/` directories and `test -f` for files), confirm removed symbols from `$UCD_RUN_DIR/contradiction-audit.md` yield zero hits (`grep -Fn -- "$sym" "$doc"` exits strictly `1`, failing on `0` or `2`), and run every documented read-only verification gate script against both passing inputs and synthetic failing inputs across conditional branches.

Completion criterion. Line-budget `awk` checks exit `0`, `$UCD_RUN_DIR/verification.txt` exists on disk, Mode 2 `diff -u` confirms zero dropped rules, removed-symbol `grep -Fn --` exits `1`, and documented gate scripts pass both passing and synthetic fail/branch checks.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| UCD-1 | Bloated AGENTS.md | Allows `AGENTS.md` to grow past 150 lines | Exhausts context budget on every turn | Cap at 150 lines and move detail to `.agents/references/` |
| UCD-2 | Transient sprint docs | Records one-off tickets or temporary bugs in repo docs | Stales immediately after merge | Record only durable architecture and persistent workflows |
| UCD-3 | Rotting paths | Uses relative paths that break after file moves | Strands downstream sessions on dead pointers | Verify every referenced path with `test -f` |
| UCD-4 | Silent overwrite | Edits `AGENTS.md` without snapshots or diff confirmation | Destroys custom project guardrails | Back up to `$UCD_RUN_DIR/backups/` and verify `diff -u` |
| UCD-5 | Codebase mutation | Edits `src/`, configs, or migrations during doc sync | Leaks doc runs into runtime behavior | Restrict edits strictly to doc and reference paths |
| UCD-6 | Stale claim copy | Copies behavioral claims from old docs without symbol checks | Propagates false architecture assumptions | Audit every claim against live code in `$UCD_RUN_DIR/contradiction-audit.md` |
| UCD-7 | Compression rule loss | Trims docs for line budget without checking backup diffs | Silently drops load-bearing caveats or tables | Inspect `diff -u` and relocate overflow to `.agents/references/` |
| UCD-8 | Deleted symbol ghosts | Names removed symbols or files inside "replaced X" or "zero old_sym" prose | Pollutes repository grep and misleads downstream agents into searching dead identifiers | Describe only live architecture in positive terms and grep docs for removed symbols in Step 6 |

## Boundary isolation

Confine writes strictly to topology-approved documentation targets (`AGENTS.md`, `CLAUDE.md` symlink or pointer to `AGENTS.md`, `CODEBASE.md`, `GLOSSARY.md`, `.agents/references/*.md`, scoped subdirectory `AGENTS.md`/`CODEBASE.md` from `topology.json`) and `$UCD_RUN_DIR/`. Leave application source code, configs, tests, and database migrations untouched, and never read `.env` directly in LLM context.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Contradiction audit | Every inherited behavioral claim verified in `$UCD_RUN_DIR/contradiction-audit.md` |
| Backups and diff guard | Step 3 `<rel_flat>.<ts>.bak` snapshots exist and Step 6 `diff -u` confirms zero dropped rules |
| Secret hygiene | Zero credentials, tokens, or raw `.env` values written to docs or `$UCD_RUN_DIR/` |
| Gate fail/branch tests | Documented verification scripts reject synthetic failures with zero masked exits |
| Line budgets and links | `awk` exits `0` (`AGENTS.md <= 150`, `CODEBASE.md <= 250`) and `test -e` exits `0` on all paths |
| Zero symbol ghosts | Removed symbols from `$UCD_RUN_DIR/contradiction-audit.md` yield `grep -Fn --` exit `1` |
| Style and punctuation | Zero dashes, zero mid-sentence colons, sentence case headings |
