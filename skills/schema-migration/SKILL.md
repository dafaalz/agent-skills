---
name: schema-migration
description: Use when authoring, reviewing, testing, or executing database schema migrations, column renames, type conversions, table splits, or batched backfills. Don't use for application query debugging (use systematic-debugging), static test fixtures (use testing-patterns), or document modeling (use codebase-design).
---

# Schema migration

Design, rehearse, and execute zero-downtime relational schema migrations across destructive DDL audits, dual-compatibility expand-contract phases, batched backfills, and up-down-up reversibility verification.

<HARD-GATE>
Write-Target Boundary. Declare `MIG_RUN_ID` before Step 1 and store run artifacts under `$MIG_RUN_DIR` (defaulting to `.agents/state/schema-migration/$MIG_RUN_ID`). Write migration code only inside repository migration directories (`database/migrations/`, `prisma/migrations/`, `src/db/migrations/`). Refuse any migration or backfill command targeting a host other than `localhost`, `127.0.0.1`, or a container-local host unless explicit per-run user approval naming target host and database is recorded in `$MIG_RUN_DIR/apply-approval.md`.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Plan and Author mode (default).** Execute Steps 1 through 4 to inspect schema volume, plan expand-contract phases, author lock-bounded migrations plus batched backfills, and rehearse up-down-up locally.
- **Audit and Rehearsal mode.** Inspect proposed migration files read-only for lock hazards, simulate them on a local shadow database, and record verification results under `$MIG_RUN_DIR`.

## Reference quick routing

| Migration concern | Reference module | Load trigger |
|---|---|---|
| Multi-phase lifecycle | [references/expand-contract.md](references/expand-contract.md) | Load in Step 2 to split renames, type changes, and contractions across releases |
| Locks and online DDL | [references/lock-timeouts-and-ddl.md](references/lock-timeouts-and-ddl.md) | Load in Step 3 for per-engine timeout syntax, concurrent indexes, and `NOT VALID` FKs |
| Batched backfills | [references/batched-backfills.md](references/batched-backfills.md) | Load in Step 3 when backfilling historic rows by primary-key chunks with throttling |

## The four-gate zero-downtime contract

1. **Destructive DDL gate.** Zero unbounded table rewrites, zero exclusive locks without timeouts, and zero direct `NOT NULL` additions on populated tables.
2. **Dual-compatibility gate.** Old and new application versions read and write simultaneously throughout transition phases.
3. **Batched backfill gate.** Historic rows update in primary-key chunks with sleep throttling and resume checkpoints.
4. **Up-down-up reversibility gate.** Forward apply, rollback, and forward re-apply succeed cleanly in local rehearsal with zero orphaned objects.

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `MIG_RUN_ID` across all steps:

```zsh
MIG_RUN_ID="${MIG_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
MIG_RUN_DIR="${MIG_RUN_DIR:-.agents/state/schema-migration/$MIG_RUN_ID}"
mkdir -p "$MIG_RUN_DIR"
```

### Step 1. Engine and schema reconnaissance

Detect database engine, version, migration toolchain, index footprint, and table volume. Inspect checked-in repository config files (`.env`, `.env.example`, compose/config files) and existing migration DDL before trusting a user-stated engine or empty-table assumption, citing the concrete schema details from existing DDL that conflict with the assumption. When a live database is reachable, run the matching engine query:

| Engine | Row-count reconnaissance query |
| --- | --- |
| PostgreSQL 14+ | `SELECT relname, n_live_tup FROM pg_stat_user_tables WHERE relname = 'target_table';` |
| MySQL 8.0+ | `SELECT TABLE_NAME, TABLE_ROWS FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'target_table';` |
| SQLite | `SELECT COUNT(*) FROM target_table;` |

Classify the change (`additive`, `backfill`, `cutover`, or `contraction`) and write `engine`, `engine_version`, `row_count_query`, `row_count`, `index_count`, `migration_toolchain`, and `change_class` to `$MIG_RUN_DIR/recon.json`.

Completion criterion. `$MIG_RUN_DIR/recon.json` exists on disk with `engine`, `engine_version`, `row_count_query`, `row_count`, `index_count`, `migration_toolchain`, and `change_class`.

### Step 2. Expand and contract phase planning

Map structural changes onto decoupled deployments per `references/expand-contract.md`. Add new columns alongside legacy columns rather than altering live columns in place; plan dual-writes, asynchronous backfills, read cutover toggles, and a separate future contraction release. Write `$MIG_RUN_DIR/phase-plan.md` containing headings `## Expand`, `## Dual-write`, `## Backfill`, `## Cutover`, and `## Contract`, each bound to a release tag or migration path.

Completion criterion. `$MIG_RUN_DIR/phase-plan.md` exists on disk with all five required phase headings mapped to release tags or file paths.

### Step 3. Author migration scripts and lock controls

Write paired up/down migration files with mandatory per-engine lock guards (`references/lock-timeouts-and-ddl.md`):

| Engine | Mandatory session timeout guard | Online index / FK pattern |
| --- | --- | --- |
| PostgreSQL 14+ | `SET lock_timeout = '2s'; SET statement_timeout = '10s';` | `CREATE INDEX CONCURRENTLY`; FK `NOT VALID` then `VALIDATE CONSTRAINT` |
| MySQL 8.0+ | `SET SESSION lock_wait_timeout = 2; SET SESSION innodb_lock_wait_timeout = 2;` | `ALGORITHM=INPLACE, LOCK=NONE` |
| SQLite | `PRAGMA busy_timeout = 2000;` | Serialized writer; treat DDL as exclusive and schedule offline |

Write batched backfills chunked by indexed primary key (`id > last_seen_id LIMIT 1000`) per `references/batched-backfills.md`.

Completion criterion. Paired up and down migration files exist on disk, and `grep -nE 'lock_timeout|lock_wait_timeout|busy_timeout' <up-migration-file>` exits with status `0`.

### Step 4. Local up-down-up rehearsal

Execute baseline tests, forward migration, rollback (`down`), and forward re-application (`up`) against a local test or shadow database using the single command matching `migration_toolchain` from `$MIG_RUN_DIR/recon.json` without `||` fallback chains:

| Toolchain | Forward migration command |
| --- | --- |
| Prisma | `npx prisma migrate deploy` |
| Knex | `npx knex migrate:latest` |
| Flyway | `flyway migrate` |
| Liquibase | `liquibase update` |
| Django | `python manage.py migrate` |
| Laravel | `php artisan migrate --force` |
| Raw SQL | `psql -v ON_ERROR_STOP=1 -f <file>` (or engine stop-on-error equivalent) |

On any non-zero exit, write the exact command and exit code to `$MIG_RUN_DIR/rehearsal-failure.json` and halt immediately without trying another toolchain. On success, record up-down-up results and lock durations in `$MIG_RUN_DIR/rehearsal-pass.json`.

Completion criterion. Forward apply, rollback, and forward re-apply all exit with status `0` within configured lock timeouts and `$MIG_RUN_DIR/rehearsal-pass.json` exists on disk.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| MIG-1 | Unindexed foreign key | Adds a foreign key without indexing the referencing column | Parent deletes trigger table-wide lock cascades | Create the referencing index concurrently before adding the FK |
| MIG-2 | Non-constant column default | Runs `ADD COLUMN ... DEFAULT now()` on legacy engines | Triggers exclusive table rewrite blocking all writes | Add column nullable, backfill in batches, then attach default |
| MIG-3 | In-place column type change | Runs `ALTER COLUMN ... TYPE ...` on a populated live table | Acquires long exclusive locks and rewrites the table | Add new column, dual-write, backfill, cut over, drop old |
| MIG-4 | Missing session lock timeout | Executes DDL without setting a session lock timeout | DDL queues behind reads and blocks all subsequent queries | Declare per-engine timeout (`lock_timeout` / `lock_wait_timeout`) first |
| MIG-5 | Single-release column rename | Runs `RENAME COLUMN` inside one deployment | Breaks running app instances querying the legacy column name | Split across Step 2 expand-contract deployments |
| MIG-6 | Unapproved remote apply | Executes migrations against staging or production without sign-off | Risks irreversible production schema corruption | Confine rehearsal locally or require `$MIG_RUN_DIR/apply-approval.md` |

## Boundary isolation

Author and audit relational DDL, migration files, and backfill scripts exclusively. Never alter frontend components, unrelated application logic, or static test seed fixtures during migration work.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Host boundary | Rehearsal ran strictly against local host or container; remote runs have `$MIG_RUN_DIR/apply-approval.md` |
| Lock safeguards | `grep -nE 'lock_timeout|lock_wait_timeout|busy_timeout'` passes on up-migration |
| Online DDL and phases | Concurrent indexes, `NOT VALID` FKs, and 5-heading `$MIG_RUN_DIR/phase-plan.md` present |
| Batched backfill | Historic updates chunked by indexed primary key with throttling |
| Up-down-up proof | `$MIG_RUN_DIR/rehearsal-pass.json` confirms forward, rollback, and re-apply exit `0` |
