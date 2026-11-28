---
name: s13n
description: Use when standardizing inconsistent code patterns across a repository, resolving architectural divergence, or installing linter guards. Don't use for deep module redesign (use codebase-design) or single-file edits (apply edits directly following AGENTS.md).
allowed-tools: Read Write Edit Glob Grep Bash
---

# Standardization (s13n)

Normalize diverging code patterns across a repository into one canonical convention protected by automated linter guards.

<HARD-GATE>
Write-Target Boundary. Declare `S13N_RUN_ID` before Step 1 and store run artifacts under `$S13N_RUN_DIR` (defaulting to `.agents/state/s13n/$S13N_RUN_ID`). In Audit mode, never modify tracked repository files. In Normalize mode, modify only source files under the resolved repository root after Step 3 passes. Never touch `vendor/`, `node_modules/`, `dist/`, `build/`, lockfiles, or generated files without explicit user approval recorded in `$S13N_RUN_DIR/write-approval.md`.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Audit mode (default).** Execute Steps 1 through 3 read-only to inventory conventions, detect divergences, and produce a canonical resolution plan without editing files.
- **Normalize mode.** Execute Steps 1 through 5 to apply mechanical formatters, update all semantic call sites, install linter guards, and verify clean builds.

## Governing principle

Never adopt a convention solely because it appears in more files. Frequency is evidence, not authority; a minority pattern often represents an active migration. Check git history and repository documentation before declaring a canonical variant.

## Precedence hierarchy

Resolve convention conflicts strictly from highest rank to lowest:

| Rank | Source | Authority | Action |
|---|---|---|---|
| 1 | Enforced tooling config (`.editorconfig`, `eslint.config.*`, `ruff.toml`, `.golangci.yml`) | Absolute | Apply executable tool rules directly |
| 2 | Repo convention docs (`AGENTS.md`, `CLAUDE.md`, `CODEBASE.md`) | Authoritative | Apply documented standard where tooling does not enforce it yet |
| 3 | Dominant unambiguous code pattern (such as 47 of 48 files) | Tentative | Recommend majority only after checking git history for active migrations |
| 4 | Explicit user confirmation | Authoritative | Ask via bounded structured choice when patterns conflict |
| 5 | Language baselines in `assets/standards/std-*.md` | Advisory | Fallback baseline only when the repository lacks local conventions |

## Reference quick routing

Load reference manuals on demand. Sixteen per-language advisory baselines (`std-ts.md`, `std-js.md`, `std-python.md`, `std-go.md`, `std-php.md`, `std-rust.md`, `std-ruby.md`, `std-java.md`, `std-csharp.md`, `std-sql.md`, `std-shell.md`, `std-html.md`, `std-css.md`, `std-yaml-json.md`, `std-docs.md`, `std-git.md`) live offline under `assets/standards/` and load only at Precedence Rank 5:

| Concern | Reference module | Load trigger |
|---|---|---|
| Divergence taxonomy and probes | [references/divergence-taxonomy.md](references/divergence-taxonomy.md) | Load in Step 2 to classify import, async, error, and config divergences |
| Architecture and file layout | [references/std-structure.md](references/std-structure.md) | Load when normalizing directory layout, module boundaries, or barrel structure |

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `S13N_RUN_ID` across all steps:

```zsh
S13N_RUN_ID="${S13N_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
S13N_RUN_DIR="${S13N_RUN_DIR:-.agents/state/s13n/$S13N_RUN_ID}"
mkdir -p "$S13N_RUN_DIR"
```

### Step 1. Reconnaissance

Inspect convention docs, formatter configs, and language distribution before touching files:

```zsh
ls -la AGENTS.md CLAUDE.md CODEBASE.md CONTRIBUTING.md .editorconfig 2>/dev/null
ls -la .eslintrc* eslint.config* .prettierrc* ruff.toml pyproject.toml .golangci.yml 2>/dev/null
find . -type f -not -path './.git/*' -not -path '*/node_modules/*' -not -path '*/vendor/*' \
  | awk -F/ '{f=$NF; if (f ~ /\./ && f !~ /^\./) {sub(/^.*\./, "", f); print f} else print "(no-ext)"}' \
  | sort | uniq -c | sort -rn | head -n 15
```

Flag active mid-migration markers (`TODO(migrate)`, dual implementations) before proposing normalization.

Completion criterion. `$S13N_RUN_DIR/inventory.md` exists on disk listing convention docs, active formatters, language extension counts, and detected migration markers.

### Step 2. Detect divergences

Probe codebase patterns using `references/divergence-taxonomy.md`:

```zsh
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E "require\(|from ['\"]|import .* from" . | head -n 30
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E '\.then\(|await |async function' . | head -n 30
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E 'throw new|raise |return Err|panic\(' . | head -n 30
```

Record file counts, sample `file.ext:line` snippets, and `git log -n 5` dates on minority variants to distinguish intentional modernizations from drift.

Completion criterion. `$S13N_RUN_DIR/divergences.md` exists on disk with file counts, sample locations, and recent commit dates for every detected variant.

### Step 3. Resolve canonical variants

Apply the Precedence hierarchy. Proceed immediately when Rank 1 or Rank 2 settles the convention. When patterns conflict without Rank 1 or 2 authority, present at most 4 major divergences per round with variant counts, sample snippets, counter-signals, and a concrete recommendation. In Audit mode, halt here after writing the plan.

Completion criterion. `$S13N_RUN_DIR/canonical.md` exists on disk recording each canonical choice, its Precedence rank, and backing file or user confirmation; in Audit mode `git diff --name-only` reports zero modified files.

### Step 4. Normalize (`Normalize` mode only)

Execute normalization in two stages:

1. **Mechanical pass.** Run native formatters and auto-fixers first (`npx prettier --write . && npx eslint . --fix`, `ruff format . && ruff check . --fix`, or `gofmt -w . && goimports -w .`).
2. **Semantic pass.** Replace deprecated variants across all definitions, call sites, tests, and docs, then install an automated linter guard (`no-restricted-imports`, Ruff `banned-api`, or equivalent) and record the guard commit hash in `$S13N_RUN_DIR/guard-commit.txt`.

Completion criterion. `! grep -rnE "<deprecated-pattern>" --exclude-dir={node_modules,.git,dist,build,vendor} .` exits with status `0` and `$S13N_RUN_DIR/guard-commit.txt` contains the linter guard commit hash.

### Step 5. Verify (`Normalize` mode only)

Run project build, test suite, linter with the new guard enabled, and a final negative grep check:

```zsh
! grep -rnE "<deprecated-pattern>" --exclude-dir={node_modules,.git,dist,build,vendor} .
```

Record exact commands and exit codes in `$S13N_RUN_DIR/verification.txt`.

Completion criterion. Project build, test suite, linter, and negative deprecation grep all exit with status `0`, and `$S13N_RUN_DIR/verification.txt` records raw passing output.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| S13N-1 | Blind majority rule | Adopts the most frequent variant without checking git history | Reverts active migrations to legacy patterns | Inspect recent commits and check Precedence hierarchy first |
| S13N-2 | Redundant user prompts | Asks the user about rules already declared in `AGENTS.md` or configs | Wastes attention and introduces convention drift | Resolve Rank 1 and Rank 2 sources before asking |
| S13N-3 | Manual whitespace edits | Hand-formats indentation or quotes instead of running formatters | Introduces typos and fights CI formatting rules | Execute native project formatters in Step 4 Stage 1 |
| S13N-4 | Partial call-site update | Updates definitions while leaving callers on the old convention | Breaks builds, type checks, and runtime callers | Search and update every caller, test, and doc reference |
| S13N-5 | Unguarded normalization | Refactors codebase without adding an automated linter rule | Deprecated pattern returns in subsequent PRs | Install a linter guard and record commit in `guard-commit.txt` |
| S13N-6 | Vendor tree mutation | Runs normalization inside `vendor/`, `node_modules/`, or `dist/` | Edits vanish on reinstall or break vendored checksums | Exclude vendor, build, and lockfile paths strictly |

## Boundary isolation

Standardize syntax, module layout, and architectural conventions exclusively. Never alter domain business logic, database schemas, public API contracts, `vendor/`, `node_modules/`, `dist/`, or lockfiles.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Precedence proof | `$S13N_RUN_DIR/canonical.md` cites Rank 1 to 4 authority or Rank 5 `assets/standards/` fallback |
| Call-site completeness | Zero remaining matches from `! grep -rnE "<deprecated-pattern>"` across source and tests |
| Linter guard | Automated guard rule installed and commit hash logged in `$S13N_RUN_DIR/guard-commit.txt` |
| Boundary hygiene | Zero edits inside `vendor/`, `node_modules/`, `dist/`, `build/`, or lockfiles |
| Build and tests | Project build, linter, and tests exit `0` with proof in `$S13N_RUN_DIR/verification.txt` |
