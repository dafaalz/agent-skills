---
name: testing-patterns
description: Use when writing automated tests, creating test fixtures, configuring mocks or testcontainers, implementing contract tests, or refactoring test suites. Don't use for bug root-cause investigation (use systematic-debugging), visual regression audits (use ui-ux-review), or manual QA checklists (author directly).
---

# Testing patterns

Build deterministic, architecture-aligned test suites with clean network boundaries, isolated fixtures, and declarative public-seam assertions across frontend, backend, and browser layers.

<HARD-GATE>
Write-Target Boundary. Declare `TST_RUN_ID` before Step 1 and store run artifacts under `$TST_RUN_DIR` (defaulting to `.agents/state/testing-patterns/$TST_RUN_ID`). Write test code only under `tests/`, `spec/`, or `__tests__/`. Keep `storageState` JSON files and captured test credentials strictly inside `.agents/state/testing-patterns/secrets/` (gitignored). Never alter production business logic, database migrations, or CI config to make a test pass.
</HARD-GATE>

## Modes

Declare the active operating mode before Step 1:
- **Author mode (default).** Execute Steps 1 through 6 sequentially to add automated suites, contract tests, and builders at public seams.
- **Optimization mode.** Execute Steps 2 through 6 to remove flaky waits, replace static fixtures with builders, and cut container startup latency.

## Reference quick routing

Load reference guides strictly on demand:

| Testing domain | Reference module | Load trigger |
|---|---|---|
| Frontend components and a11y | [references/frontend-patterns.md](references/frontend-patterns.md) | Load for component trees, MSW v2 transport mocks, and accessible queries |
| Backend services and contracts | [references/backend-patterns.md](references/backend-patterns.md) | Load for Testcontainers databases, API contracts, Pact, and property fuzzing |
| Browser E2E journeys | [references/e2e-patterns.md](references/e2e-patterns.md) | Load for Tier 1 Playwright journeys, semantic locators, and `storageState` reuse |
| Fluent test data builders | [references/test-data-builders.md](references/test-data-builders.md) | Load for DAMP builders, valid defaults, and parallel tenant isolation |
| Seam and mock anti-patterns | [references/tdd-anti-patterns.md](references/tdd-anti-patterns.md) | Load in Step 1 for seam selection and mock isolation pitfalls |
| Pre-commit test gates | [references/pre-commit-hooks.md](references/pre-commit-hooks.md) | Load when wiring Husky or lint-staged pre-commit test hooks |
| Test matrices and charters | [references/test-matrix-and-charters.md](references/test-matrix-and-charters.md) | Load for boundary value analysis, equivalence partitioning, and exploratory charters |

## Workflow

Bind run-scoped state paths once before Step 1 and keep the same `TST_RUN_ID` across all steps:

```zsh
TST_RUN_ID="${TST_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
TST_RUN_DIR="${TST_RUN_DIR:-.agents/state/testing-patterns/$TST_RUN_ID}"
mkdir -p "$TST_RUN_DIR" .agents/state/testing-patterns/secrets
```

### Step 1. Seam selection and red-green loop

Apply TDD in vertical slices against public contracts:

1. Inspect caller interfaces and target public methods, API endpoints, or top-level component boundaries; consult `references/tdd-anti-patterns.md` to avoid private collaborator coupling.
2. Run red (failing test proving missing behavior, not syntax error), green (minimal passing code), and refactor per slice.
3. Record target seams and red-green slice outcomes in `$TST_RUN_DIR/test-plan.md`.

Completion criterion. `$TST_RUN_DIR/test-plan.md` exists on disk listing verified public seams and completed red-green cycles per vertical slice.

### Step 2. Scope and tier alignment

Select the distribution matching system topology and append the scope matrix to `$TST_RUN_DIR/test-plan.md`:

* **Testing Trophy (web apps and UI).** Emphasize integration suites; keep unit tests for pure functions and state machines.
* **Testing Pyramid (domain-rich monoliths).** Anchor on fast domain unit tests, service integration tests, and minimal E2E journeys.
* **Testing Honeycomb (microservices and events).** Focus on service integration tests and Pact contracts.
* Restrict browser E2E strictly to Tier 1 revenue or auth journeys; push form edge cases to component integration tests.

Completion criterion. `$TST_RUN_DIR/test-plan.md` records the chosen distribution tier and excluded cross-tier duplicate coverage.

### Step 3. Fluent test data builders

Construct fixtures using DAMP builders per `references/test-data-builders.md`:

1. Replace raw SQL inserts and static JSON dumps in test bodies with fluent builders where bare `build()` yields a valid persistable entity.
2. Override only test-specific fields (`withStatus()`, `withTier()`) and inject sequential counters or random IDs into unique keys and tenant IDs for parallel safety.
3. Record the chosen builder pattern and any permitted shared setup files in `$TST_RUN_DIR/fixture-strategy.md`.

Completion criterion. `$TST_RUN_DIR/fixture-strategy.md` exists on disk and `grep -rnE 'INSERT INTO|JSON\.parse.*\.json' tests/ spec/ __tests__/ --include='*.test.*' --include='*.spec.*' 2>/dev/null` returns zero matches outside shared setup files listed in `$TST_RUN_DIR/fixture-strategy.md`.

### Step 4. Network and dependency isolation

Isolate external boundaries using environment-native tools:

1. **Frontend network.** Intercept HTTP at the transport layer with MSW v2 (`references/frontend-patterns.md`), resetting handlers after each test and failing on unhandled requests.
2. **Backend persistence.** Run ephemeral real databases via Testcontainers (`references/backend-patterns.md`) instead of SQLite or H2 emulators, sharing a singleton container with cascading table truncation. On Linux hosts, mount storage on `tmpfs`. On macOS Darwin, never attempt host `tmpfs` mounts; rely on container-internal `/dev/shm` tmpfs inside Docker Desktop, OrbStack, or Colima, and record `container-tmpfs`, `host-tmpfs`, or `disk-fallback` (with reason) in `$TST_RUN_DIR/tmpfs-status.txt`.
3. **Microservice contracts.** Verify cross-service schemas with consumer-driven Pact contracts.

Completion criterion. `$TST_RUN_DIR/tmpfs-status.txt` exists on disk containing `container-tmpfs`, `host-tmpfs`, or `disk-fallback` with rationale, and isolated network plus persistence test hooks pass.

### Step 5. Declarative assertions

Evaluate observable behavior and accessibility trees rather than internals:

1. Assert on rendered DOM, HTTP responses, or persisted rows; restrict call-count spies strictly to external side-effect boundaries (payments, email).
2. Query UI elements in order `getByRole`, `getByLabelText`, `getByPlaceholderText`, `getByText`, using `getByTestId` only for non-semantic controls and never CSS classes or XPath.
3. Use auto-waiting web-first assertions (`expect(locator).toBeVisible()`, `toHaveText()`) instead of static snapshots, `sleep()`, `waitForTimeout()`, or `networkidle`.

Completion criterion. `grep -rnE '(waitForTimeout|networkidle)' tests/ spec/ __tests__/ 2>/dev/null` returns zero matches and assertions inspect only public outputs, accessible roles, or persisted state.

### Step 6. Speed and determinism verification

Confirm latency budgets and parallel stability:

1. Measure per-tier p50 durations against configured runner budgets (or establish a baseline in `$TST_RUN_DIR/latency-baseline.txt`, targeting sub-second integration tests and 10 to 30 second E2E journeys).
2. Reuse pre-authenticated `storageState` files from `.agents/state/testing-patterns/secrets/` instead of repeating UI logins.
3. Run the full suite three consecutive times across parallel workers.

Completion criterion. Three consecutive parallel suite runs exit with status `0` and `$TST_RUN_DIR/latency-baseline.txt` records passing per-tier median durations.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| TST-1 | Private seam coupling | Asserts on internal state fields or private helper calls | Breaks on safe refactors and misses real regressions | Assert on public contracts, DOM output, HTTP responses, or DB rows |
| TST-2 | Arbitrary sleep waits | Uses `sleep()`, `waitForTimeout()`, or `networkidle` | Creates race-prone flakes and slows CI | Use web-first auto-waiting locators or explicit response listeners |
| TST-3 | Brittle DOM selectors | Queries elements via CSS utility classes, tags, or XPath | Fails on styling edits and ignores accessibility | Query via `getByRole`, `getByLabelText`, or `getByText` |
| TST-4 | Static fixture dumps | Embeds raw `INSERT INTO` SQL or giant JSON blobs in tests | Obscures intent and breaks parallel isolation | Use fluent DAMP builders with unique counters (`references/test-data-builders.md`) |
| TST-5 | In-memory DB substitution | Swaps PostgreSQL or MySQL for SQLite or H2 in tests | Hides dialect, constraint, and lock bugs | Run real containerized databases via Testcontainers |
| TST-6 | Global fetch monkey-patch | Overwrites `global.fetch` or Axios internals per test | Bypasses serialization and hides unhandled requests | Intercept at the transport layer with MSW v2 in strict mode |
| TST-7 | Host tmpfs on macOS | Attempts host-side `tmpfs` mount on Darwin | Crashes because macOS kernel lacks Linux `tmpfs` | Use container-internal `/dev/shm` or record `disk-fallback` |
| TST-8 | Committed auth secrets | Saves Playwright `storageState` cookies inside tracked folders | Leaks session tokens into git history | Write `storageState` strictly inside gitignored `.agents/state/testing-patterns/secrets/` |
| TST-9 | Unchecked serializer round-trip | Asserts only non-error return on binary encode/decode | Misses field width mismatches that shift the stream until EOF | Assert every decoded field value and verify exact stream EOF |
| TST-10 | Guessed wire layout | Hardcodes byte offsets, field widths, or record strides in tests from memory | Fails assertions or checks wrong bytes when layout differs from production | Read authoritative layout definitions or import shared constants before writing wire-format tests |
| TST-11 | Container-only cross-platform contracts | Relying solely on heavy cross-platform containers to verify portable contracts such as shader or schema compilation, cross-adapter action parity, manifest keys, or archive sanitization | Exhausts host disk space and slows edit loops while leaving regressions undetected whenever containers are absent | Assert cross-platform contracts directly on the host with fast native validators and static parity tests, reserving containers strictly for OS-kernel or driver integration gates and pruning build caches afterward |
| TST-12 | Isolated-stage tests masking pipeline drift | Tests individual transform or validator helpers only in isolation with normalized fixtures without verifying end-to-end conservation or calibration across composed stages | Adjacent stages double-apply scaling or evaluate thresholds in the wrong unit domain while every isolated unit test stays green | Pair helper unit tests with end-to-end invariant and conservation tests across full pipeline boundaries using realistic high and low magnitude stimuli |
| TST-13 | Runtime API bypass in tests | Mutates internal state or substitutes wrong runtime or environment configs instead of calling public runtime entrypoints | Produces false passes that hide broken user flows and missing snapshots | Route test actions through public controller or bridge APIs matching live caller input |
| TST-14 | Vacuous or empty-state tests | Writes tautological disjunctions, error constructor echo checks, or empty-state no-throw assertions | Passes even when production logic leaks, throws, or skips cleanup on real data | Populate realistic state with shared references and timeout or error paths, verifying the test fails when behavior breaks |

## Boundary isolation

Confine edits strictly to test directories (`tests/`, `spec/`, `__tests__/`), builders, and mock handlers. Never weaken production validation, alter database constraints, or commit credentials from `.agents/state/testing-patterns/secrets/`.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Public seams | Assertions verify public behavior, accessible roles, or persisted rows |
| Deterministic waits | Zero `sleep()`, `waitForTimeout()`, or `networkidle` calls |
| Builder fixtures | Zero raw `INSERT INTO` or static JSON dumps in test bodies |
| Isolated boundaries | MSW v2 for frontend HTTP; Testcontainers with `tmpfs-status.txt` (`container-tmpfs`, `host-tmpfs`, or `disk-fallback`) |
| Parallel determinism | Three consecutive parallel runs pass within `$TST_RUN_DIR/latency-baseline.txt` budgets |
| Secret hygiene | All `storageState` files confined to gitignored `.agents/state/testing-patterns/secrets/` |
