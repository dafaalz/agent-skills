# Repository layout, naming, and file organization

Language-agnostic rules for top-level layout, feature-first vs layer-first organization, naming case per artifact type, module boundaries, and artifact colocation.

## 1. Top-level layout and layer boundaries

Adopt the ecosystem default root contract and document any deviation in repo docs (`assets/standards/std-docs.md`):

| Concern | Convention | Notes |
| --- | --- | --- |
| Hand-written source | `src/`, or Maven `src/main/java` | Python prefers `src/` over flat layout so imports resolve to installed editable packages |
| Tests | `tests/` (Rust, Python) or colocated `*.test.ts` | Pick one placement pattern and one pytest file convention per repo |
| Build output | `target/`, `dist/`, `build/`, `out/`, `__pycache__/` | Git-ignored and never imported by source |
| Migrations | `alembic/versions/`, `migrations/`, `db/migration/` | Append-only, version-ordered (`V1.1__Desc.sql` in Flyway), immutable once applied |
| Generated code | `generated/`, `gen/`, `*.pb.go` | Marked via `.gitattributes` / header, excluded from lint, reproducible in CI |
| Fixtures & scripts | `fixtures/`, `testdata/`, `scripts/`, `tools/` | Never importable by production source |
| Package config | Root `package.json`, `pyproject.toml`, `Cargo.toml`, `pom.xml` | Environment secrets stay in env vars or untracked `.env` (`assets/standards/std-yaml-json.md`) |

Keep feature-first (`src/billing/{api,service,repo}.ts`) vs layer-first (`src/{controllers,services,repositories}/billing.ts`) pure at the same directory level, and enforce one-way dependency flow (`presentation -> application -> domain`, with `infrastructure` implementing domain/application ports and `domain/` compiling with zero framework or I/O imports).

## 2. Naming conventions per artifact type

| Artifact | Convention | Rule / example |
| --- | --- | --- |
| Directories | `kebab-case` (JS/TS), `snake_case` (Python), `lowercase` (Go/Java) | `order-history/`, `order_history/`, `orderhistory/` |
| JS/TS files | `PascalCase.tsx` (components), `kebab-case.ts` (modules) | `UserProfile.tsx`, `parse-invoice.ts`; npm packages lowercase URL-safe |
| Python modules | `snake_case.py`, `*.pyi` colocated, `py.typed` marker | Underscores discouraged in package names; `<pkg>-stubs` for stub-only |
| Go packages & files | `lowercase` without `_` or `mixedCaps` | Package + symbol read together (`http.Server`, avoid `util`/`common`) |
| Java & PHP classes | `PascalCase.{java,php}` matching top-level class / PSR-4 FQCN | Subdirectory case matches PSR-4 sub-namespaces; `package-info.java` for package annotations |
| In-file symbols | Verb functions, predicate booleans (`is*`/`has*`/`can*`), `UPPER_SNAKE` constants | Ban vague names (`data`, `info`, `manager`, `processor`, `util`, `helpers`, `common`, `misc`, `tmp`, `new`, `old`) |

## 3. Module boundaries, barrels, and size limits

Expose exactly one public entrypoint per module and block deep internal imports (`"exports"` and `#internal/*.js` `"imports"` in `package.json`, package `__init__.py`, Go compiler-enforced `internal/`, Rust `pub use`, PSR-4 autoload).

- **Barrels (`index.ts`).** Prefer direct module imports (`./utils/slash.js`) so bundlers do not transform an entire directory; where a deliberate public barrel is exported, declare `"sideEffects": false` (or an explicit effectful file array).
- **Size limits.** Treat `max-lines` (ESLint `300`), `too-many-lines` (`C0302`, Pylint `1000`), and `FileLength` (Checkstyle `2000`) as cohesion triggers; split when a file exports multiple unrelated concepts or disjoint import groups.

## 4. Common pitfalls and verification checklist

| Pitfall | Why it fails | Fix |
| --- | --- | --- |
| Mixed roots or test placement | Tooling resolves imports inconsistently and misses tests | Enforce one source root (`src/`) and one test layout |
| Growing `utils/` or `common/` | Accumulates unrelated dependencies and merge conflicts | Split by domain concept (`stringset/`, `dates/`, `http/`) |
| Editing applied migrations or generated files | Environments drift and next build overwrites manual edits | Add a new append-only migration; fix the generator and regenerate |
| Missing module entrypoints | Consumers couple to internal files | Add `"exports"` / `internal/` / `__init__.py` and enforce in CI |

Verify before completing structure standardization:
1. Classify every root entry, verify one importable source root, and ensure build artifacts are git-ignored.
2. Confirm `domain/` compiles with zero imports from `application/`, `infrastructure/`, or `presentation/`.
3. Check file casing, banned ambiguous directories (`utils`/`helpers`/`common`), module entrypoints, and monorepo cross-package `"exports"`.
4. Confirm migrations are append-only, generated code regenerates cleanly, and tests match the runner glob.
