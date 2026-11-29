---
name: laravel
description: Use when building, modifying, reviewing, testing, or debugging Laravel applications, Eloquent queries, Artisan commands, Blade or Livewire components, Inertia adapters, Form Requests, migrations, or queue jobs. Don't use for non-PHP stacks (author stack-specific code directly), static sites (use frontend-design), or plain WordPress themes (author WordPress theme code directly).
---

# Laravel

Build, refactor, and debug Laravel applications using native Artisan inspection, test-first execution (`testing-patterns`), and project conventions. Delegate open-ended feature design to `brainstorming` or `writing-plans` before coding.

<HARD-GATE>
Write-Target Boundary. Declare `LAR_RUN_ID` before Step 1 and store run artifacts under `$LAR_RUN_DIR` (defaulting to `.agents/state/laravel/$LAR_RUN_ID`). Write application changes strictly inside `app/`, `routes/`, `resources/`, `database/`, `tests/`, and `config/`. Never edit `vendor/`, `composer.lock`, existing migration timestamps, or core framework files, and never run `php artisan migrate` against non-local databases without explicit approval recorded in `$LAR_RUN_DIR/migrate-approval.md`.
</HARD-GATE>

## Modes

Declare one execution mode before Step 1:
- **Feature mode (default).** Execute Steps 1 through 4 using failing-first Pest or PHPUnit tests for new routes, models, Form Requests, and components.
- **Diagnostic mode.** Execute Steps 1 through 4 targeting `storage/logs/laravel.log` inspection and minimal reproducing tests without introducing architectural scaffolding.

## Reference quick routing

| Application concern | Reference module | Load trigger |
|---|---|---|
| CLI introspection, logs, Boost | [references/cli-introspection.md](references/cli-introspection.md) | Always load in Step 1 for Artisan inspection and `search-docs` detection |
| Eloquent queries, N+1, migrations | [references/eloquent-and-database.md](references/eloquent-and-database.md) | Load in Step 2 and Step 3 when changing models, scopes, casts, or schemas |
| Controllers, Form Requests, routes | [references/routing-and-controllers.md](references/routing-and-controllers.md) | Load in Step 2 and Step 3 when wiring routes, middleware, or API resources |
| Pest, PHPUnit, HTTP fakes | [references/testing-patterns.md](references/testing-patterns.md) | Load in Step 3 and Step 4 when authoring feature tests or mocking services |
| Policies, SQL safety, mass assignment | [references/security-and-hardening.md](references/security-and-hardening.md) | Load in Step 2 and Step 3 whenever handling input, auth policies, or raw SQL |

## Workflow

Bind run-scoped state paths once before Step 1:

```zsh
LAR_RUN_ID="${LAR_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
LAR_RUN_DIR="${LAR_RUN_DIR:-.agents/state/laravel/$LAR_RUN_ID}"
mkdir -p "$LAR_RUN_DIR"
```

### Step 1. Environment and runtime probe

Run `php artisan --version`, inspect affected schemas and routes (`php artisan model:show <ModelName>` and `php artisan route:list --name=<routeName>`), and detect the `laravel/boost` MCP `search-docs` tool (falling back to native Artisan commands in `references/cli-introspection.md` or reading `vendor/` source directly when absent).

Completion criterion. Terminal output confirms Laravel version, PHP runtime, affected schemas, and registered routes.

### Step 2. Convention mapping and target plan

Audit sibling controllers, models, migrations, and tests for project conventions, match touched layers against the routing table above, and write affected paths with section anchors to `$LAR_RUN_DIR/edit-plan.md`.

Completion criterion. `$LAR_RUN_DIR/edit-plan.md` exists on disk listing every target path and matching reference guide.

### Step 3. Test-first implementation and boundary isolation

Apply minimal modifications:
1. Establish a failing Pest or PHPUnit test (`testing-patterns`) and record the failing run in `$LAR_RUN_DIR/red-test.txt`. In Diagnostic mode, inspect `storage/logs/laravel.log` (`systematic-debugging`) to reproduce the exception first.
2. Confine queries to Eloquent models, repositories, or query scopes (keeping Blade, Inertia controllers, and `JsonResource` query-free), validate request inputs in Form Requests passing only `$request->validated()`, parameterize any raw SQL, and eager-load relationships with `with()` or `loadMissing()`.

Completion criterion. `$LAR_RUN_DIR/red-test.txt` records the initial reproducing/failing command, Form Requests isolate validation, and relationships eager-load cleanly.

### Step 4. Verification pass

Run `php artisan test --filter=<TestClassOrMethod>`, execute `vendor/bin/pint --test` when installed (otherwise record `pint: absent` plus test exit status in `$LAR_RUN_DIR/verification.txt`), and review `git diff` for missing validation, N+1 queries, or unparameterized SQL.

Completion criterion. Targeted tests exit `0`, and `$LAR_RUN_DIR/verification.txt` records clean Pint output or `pint: absent`.

## Decision rules

- Audit sibling files before creating new abstractions so existing repository conventions win.
- Prefer native Laravel utilities over custom helpers; fix broken test fixtures instead of disabling CSRF, middleware, or policies.
- Keep secrets strictly inside `.env` and `config/` reads, never hardcoded in PHP files.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| LAR-1 | Queries in views or controllers | Runs Eloquent queries inside Blade templates, Inertia props, or `JsonResource` | Couples rendering to persistence and triggers hidden N+1 queries | Move queries to models, scopes, or services with `with()` eager loads |
| LAR-2 | Raw `$request->all()` writes | Passes unvalidated request arrays into `create()` or `update()` | Opens mass-assignment vulnerabilities and validation bypasses | Extract Form Request rules and pass `$request->validated()` |
| LAR-3 | Unconstrained non-local migrate | Runs `php artisan migrate` against staging or production unapproved | Mutates live schemas and risks destructive data locks | Require `$LAR_RUN_DIR/migrate-approval.md` before non-local runs |
| LAR-4 | Disabling security middleware | Calls `withoutMiddleware()` or weakens policies to force tests green | Masks authorization and CSRF regressions in production | Fix test user factories and auth actingAs fixtures instead |
| LAR-5 | Unverified or unformatted skip | Skips `vendor/bin/pint` or targeted test filters before completion | Ships failing test cases and style regressions | Run filtered tests plus Pint and log status in `$LAR_RUN_DIR/verification.txt` |

## Boundary isolation

Modify only Laravel application directories (`app/`, `routes/`, `resources/`, `database/`, `tests/`, `config/`) and `$LAR_RUN_DIR/`. Keep `vendor/`, `composer.lock`, existing migration timestamps, `.env` keys, and framework internals untouched.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Query confinement | Queries confined to models, scopes, or repositories with `with()`/`loadMissing()` |
| Validation and auth | Inputs via Form Requests (`$request->validated()`); middleware and policies active |
| SQL and secrets | Raw SQL parameterized; zero hardcoded credentials outside `.env` and `config/` |
| Tests and style | `php artisan test --filter=...` exits `0`; Pint clean or logged in `verification.txt` |
