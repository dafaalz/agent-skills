# Documentation drift heuristics

Techniques and signals for auditing codebase documentation drift and applying safe incremental updates.

## Drift signals

Documentation drifts when code implementation mutates while documentation remains static. Monitor these seven signals to determine whether `CODEBASE.md` or `AGENTS.md` require updates:

### 1. Asymmetric git diff
Examine recent git commits (falling back safely on shallow clones or short history) plus live working tree status:
```bash
git status --short && git log -n 5 --name-only --pretty=format:
```
If commits modify core application files without any corresponding commit touching `CODEBASE.md`, documentation drift is present.

### 2. Migration and schema drift
Inspect the database migration directory (`database/migrations/`, `migrations/`, or `prisma/schema.prisma`). If any migration file has a timestamp newer than the `Last verified on YYYY-MM-DD` date in `CODEBASE.md`, refresh the schema source-of-truth pointers and CLI introspection commands inside `<!-- BEGIN AUTO GENERATED: DATABASE_SCHEMA -->`.

### 3. Route entrypoint divergence
Inspect route declaration files (`routes/api.php`, `src/route.tsx`, `config/routes.rb`). If new route entrypoints or router roots are absent from `<!-- BEGIN AUTO GENERATED: ROUTING_MATRIX -->` in `CODEBASE.md`, update the entrypoint pointers and discovery commands (never paste full static route tables).

### 4. Manifest and dependency drift
Compare package manifests (`composer.json`, `package.json`, `Cargo.toml`) against the Technology Stack table in `CODEBASE.md`. New major libraries, upgraded framework versions, or added linters must be reflected in both `AGENTS.md` (commands) and `CODEBASE.md` (stack table).

### 5. Staleness rule expiration
Parse the verification metadata at the top of `CODEBASE.md`:
```markdown
Last verified on YYYY-MM-DD
```
If the elapsed time between the verified date and the current system date exceeds 28 days (4 weeks), trigger an automatic verification pass across database migrations, routes, and operational commands.

### 6. Environment and database configuration drift
Compare non-secret driver keys in `.env` (`DB_CONNECTION` only, never reading or copying passwords, tokens, or credentials) and live runtime database status (`php artisan db:show` or equivalent) against the Technology Stack table in `CODEBASE.md`. Never assume `.env.example` or existing documentation reflects the active driver when `.env` exists on disk, and never write raw `.env` values into docs or `$UCD_RUN_DIR/`.

### 7. Behavioral claim contradiction
Audit inherited behavioral claims in `AGENTS.md` and `CODEBASE.md` against actual code symbols before keeping or paraphrasing them:
- Concurrency and locking claims (check threads, worker pools, locks, or queues in live source files).
- Allocation, caching, and runtime lifecycle claims (check buffer bounds, state lifecycles, and hot paths in source code).
- CLI flag and mode side-effect claims (check entrypoints for dry-run, headless, or default behaviors).
- Verification gate fidelity (confirm documented scripts propagate non-zero failures without `|| true` swallowing main exits and cover all documented branches).

Record each claim as `CONFIRMED` or `CONTRADICTED` with exact `file.ext:line` evidence in `$UCD_RUN_DIR/contradiction-audit.md` (under `.agents/state/upsert-codebase-docs/$UCD_RUN_ID/`).

## Safe incremental synchronization procedure

When updating existing documentation files, follow this non-destructive update procedure:

### 1. Identify synchronization delimiters
In `CODEBASE.md`, identify bounded comment markers:
- `<!-- BEGIN AUTO GENERATED: STACK_MATRIX -->`
- `<!-- BEGIN AUTO GENERATED: DATABASE_SCHEMA -->`
- `<!-- BEGIN AUTO GENERATED: ROUTING_MATRIX -->`

### 2. Isolate developer customizations
Content outside these comment boundaries represents custom architectural notes, subsystem explanations, and design rationale written manually by engineers. Preserve valid custom notes outside the delimiters, modifying prose outside delimiters only to fix `CONTRADICTED` claims from Signal 7 or strip deleted symbol ghosts (`UCD-8`).

### 3. Replace delimited contents
Extract the latest state from the codebase (e.g. running `php artisan route:list`, reading new migrations, or inspecting `package.json`). Replace only the lines sitting between the matching `BEGIN` and `END` comments.

### 4. Refresh the verification timestamp
Update the header timestamp to the current ISO date:
```markdown
Last verified on 2026-09-24
```

### 5. Audit line length bounds
Verify that the updated `CODEBASE.md` remains at or below 250 lines. If new entities or routes caused the file to exceed 250 lines, extract secondary domains into `.agents/references/<domain>.md`.

### 6. Diff against backup and negative-test gates
Run `diff -u` against the Step 3 `.bak` file (accepting exit `0` or `1`, failing on `> 1`) so line compression never strips relocation specs, mode caveats, or critical rules. For every documented verification script or multi-branch gate command, execute both a passing run and a synthetic failing input (`exit != 0`), plus every `if` threshold branch (using synthetic logs when needed).
