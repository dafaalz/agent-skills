---
name: react
description: Use when auditing or optimizing React and Next.js application performance, component waterfalls, bundle sizes, Server Actions, or re-render dependencies. Don't use for CSS design (use frontend-design), UX usability critiques (use ui-ux-review), UI prototyping (use prototype), CSS or spring animations (use ui-motion), or implementation plans (use writing-plans).
---

# React

Profile and optimize React and Next.js applications by eliminating network waterfalls, shrinking client bundles, hardening RSC boundaries, and removing unnecessary re-renders.

<HARD-GATE>
Write-Target Boundary. Declare `REACT_RUN_ID` before Step 1 and store all run artifacts under `$REACT_RUN_DIR` (defaulting to `.agents/state/react/$REACT_RUN_ID`). In Audit mode, never modify source files outside `$REACT_RUN_DIR`. In Optimize mode, modify only component files, dynamic import boundaries, Server Action files, and RSC or client boundary declarations. Never alter backend API route contracts, database schemas, business validation, or accessibility attributes. Emit `$REACT_RUN_DIR/audit-report.md` before changing code.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Audit mode (default).** Profile bundles, waterfalls, and re-renders across Steps 1 through 3, writing `$REACT_RUN_DIR/audit-report.md` without modifying application source files.
- **Optimize mode.** Execute Steps 1 through 4 to restructure Server and Client boundaries, stream Suspense trees, split chunks, upgrade action hooks, and verify build plus test exit codes.

## Reference quick routing

Load reference manuals on demand. Individual rule catalogs (`72` files) live offline under `assets/rules/<prefix>-<name>.md` for targeted single-file reads without loading unused categories:

| Optimization domain | Reference module | Load trigger |
|---|---|---|
| Render and network optimization | [references/render-optimization.md](references/render-optimization.md) | Load for React 19 mutations, Core Web Vitals profiling, and waterfall elimination |

## Workflow

Bind run-scoped state paths once before Step 1 and keep the same `REACT_RUN_ID` across all steps:

```zsh
REACT_RUN_ID="${REACT_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
REACT_RUN_DIR="${REACT_RUN_DIR:-.agents/state/react/$REACT_RUN_ID}"
mkdir -p "$REACT_RUN_DIR"
```

### Step 1. Toolchain probe and baseline capture

Probe runtime versions, compiler flags, and performance symptoms before editing code:

1. Inspect React version, Next.js version, and React Compiler status from `package.json` and Next.js config:
```zsh
node -e "const fs=require('fs'),p=JSON.parse(fs.readFileSync('package.json','utf8')),d={...p.dependencies,...p.devDependencies},c=['next.config.ts','next.config.mjs','next.config.js'].find(f=>fs.existsSync(f));console.log({react:d.react,next:d.next,compiler:Boolean(d['babel-plugin-react-compiler']||(c&&/reactCompiler\s*:\s*true/.test(fs.readFileSync(c,'utf8'))))})"
```
2. Run TypeScript diagnostics with Next.js route typegen (`npx next typegen && npx tsc --noEmit`).
3. Profile rendering or network waterfalls and record `react_version`, `next_version`, `compiler`, `tsc_errors`, `perf_metric_name`, `perf_metric_baseline`, `perf_metric_threshold`, `perf_metric_source` (`lighthouse-json`, `web-vitals-lib`, `next-bundle-analyzer`, or `manual-profiler`), and `perf_metric_source_path` in `$REACT_RUN_DIR/baseline.json`. Reject any baseline lacking a raw measurement artifact path.

Completion criterion. `$REACT_RUN_DIR/baseline.json` exists on disk with `tsc_errors` equal to `0` and a valid `perf_metric_source_path`.

### Step 2. Version triage and rule selection

Filter rule categories by the React version recorded in `$REACT_RUN_DIR/baseline.json`:

* **React 19 or later.** All categories apply, including `server-` rules and modern action hooks.
* **React 18.** Skip `useActionState` and `useOptimistic`; use `useTransition` for pending states, retain `forwardRef`, and skip compiler-specific rules when `compiler` is `false`.
* **React 17 or earlier.** Skip all Server Component and Server Action rules; confine optimizations to `bundle-`, `client-`, and `rerender-`.

Inspect matching rule files under `assets/rules/<prefix>-<name>.md` and verify server authorization plus Client DTO serialization safety before editing. Persist `react_version`, `applied_categories`, and `selected_rule_files` to `$REACT_RUN_DIR/rule-selection.json`.

Completion criterion. `$REACT_RUN_DIR/rule-selection.json` exists on disk with `react_version`, `applied_categories`, and `selected_rule_files` pointing to existing files under `assets/rules/`.

### Step 3. Audit report and surgical optimization

Write defect citations and remediation steps to `$REACT_RUN_DIR/audit-report.md`. In `Audit` mode, halt here without modifying application files. In `Optimize` mode, apply minimal edits strictly aligned with `selected_rule_files`:

* Upgrade legacy `useState`/`useEffect` mutation flows to React 19 `useActionState`, `useOptimistic`, and uncontrolled `FormData` only after confirming draft input survives network failure per `ui-ux-review` `INV-7`. Retain controlled state if uncontrolled migration drops draft persistence.
* Declare Server Actions in dedicated `'use server'` files (never inside `'use client'` modules), verify session and tenant authorization inside the action, and return serializable discriminated unions (`ActionState { ok: boolean, error: string | null }`) rather than throwing raw errors.
* Skip manual `useMemo`, `useCallback`, and `React.memo` when `compiler` is `true`; use immutable derivations (`.toSorted()`) and standard React 19 `ref` props.
* Separate immediate local thumb state from transitioned data filtering on high-frequency sliders, and use `.reduce()` instead of `Math.max(...array)` on dynamic arrays.

Completion criterion. `$REACT_RUN_DIR/audit-report.md` exists on disk with `file.ext:line` citations, and in `Audit` mode `git diff --name-only` reports zero modified application source files.

### Step 4. Verification pass (`Optimize` mode only)

Run route typegen, type checking, tests, and post-change profiling:

```zsh
npx next typegen && npx tsc --noEmit && npm test
```

Record post-change metrics and pass status in `$REACT_RUN_DIR/verification.json` comparing against `$REACT_RUN_DIR/baseline.json`.

Completion criterion. `npx next typegen && npx tsc --noEmit && npm test` exits with status `0` and `$REACT_RUN_DIR/verification.json` records verified metric improvement against `$REACT_RUN_DIR/baseline.json`.

## Rule categories by priority

| Priority | Category | Impact | Prefix | Focus |
| --- | --- | --- | --- | --- |
| 1 | Eliminating waterfalls | CRITICAL | `async-` | Parallelize requests, defer await, stream with Suspense |
| 2 | Server Actions and security | CRITICAL | `server-` | Server Action auth, RSC caching, narrow client serialization |
| 3 | Bundle size optimization | HIGH | `bundle-` | Tree-shaking, dynamic imports, eliminate barrel files |
| 4 | Client-side data fetching | MEDIUM-HIGH | `client-` | SWR deduplication, passive listeners, compact storage |
| 5 | Re-render optimization | MEDIUM | `rerender-` | Primitive dependencies, state colocation, deferred values |
| 6 | Rendering performance | MEDIUM | `rendering-` | Content visibility, ternary conditionals, SVG wrappers |
| 7 | JavaScript performance | LOW-MEDIUM | `js-` | Map and Set lookups, early exits, loop hoisting |
| 8 | Advanced patterns | LOW | `advanced-` | Stable callback refs, single initialization, handler refs |

Individual rule specifications and before/after code samples live in `assets/rules/<prefix>-<name>.md`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| RCT-1 | Sequential RSC waterfall | Awaits independent async fetches or `cookies()` sequentially | Adds round-trip latencies serially to TTFB | Run independent reads via `Promise.allSettled` with `AbortController` timeout |
| RCT-2 | Unauthenticated Server Action | Exports `'use server'` mutation without session and tenant checks | Exposes public POST endpoint to unauthorized writes | Validate session and tenant ownership inside every Server Action |
| RCT-3 | Raw ORM boundary leak | Passes un-narrowed database entities across `'use client'` props | Leaks private columns and bloats RSC flight payload | Map props to minimal serializable DTOs and guard models with `experimental_taintObjectReference` |
| RCT-4 | Redundant compiler memoization | Adds manual `useMemo`/`useCallback` when React Compiler is active | Obscures code and interferes with compiler memoization boundaries | Omit manual memo wrappers when `compiler` is `true` and use immutable `.toSorted()` |
| RCT-5 | Barrel import bundle bloat | Imports single utilities or icons from top-level barrel index files | Pulls unused modules into client chunks | Import directly from leaf module paths or use dynamic `import()` |
| RCT-6 | Uncontrolled draft wipe | Migrates controlled forms to uncontrolled `FormData` without error recovery | Loses user input on network timeout and violates `ui-ux-review` `INV-7` | Retain controlled draft state or persist values on submission failure |
| RCT-7 | Spread call-stack overflow | Calls `Math.max(...array)` or `Math.min(...array)` on unbounded datasets | Throws `RangeError` once array length exceeds JS engine stack limits | Compute numeric aggregates with `.reduce()` |
| RCT-8 | Throttled slider input | Couples slider thumb position directly to heavy synchronous list filtering | Freezes pointer tracking on every drag frame | Store thumb position in immediate local state and defer filtering with `useTransition` |

## Boundary isolation

Confine optimizations strictly to component rendering patterns, bundle splitting, and data fetching:

* Preserve backend API route contracts, database schemas, business validation, visual tokens, and accessibility attributes (`aria-*`, keyboard handlers, semantic elements).
* Declare `'use client'` explicitly at the top of client component files and narrow internal client props to serializable DTOs guarded by `experimental_taintObjectReference`.
* Type Next.js 15 `params` and `searchParams` as Promises (`Promise<{ slug: string }>`) and await them concurrently with `cookies()`.
* Guard concurrent RSC reads with `Promise.allSettled` and an `AbortController` timeout signal so single query failures do not crash the page.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Baseline artifact | `$REACT_RUN_DIR/baseline.json` records versions, `compiler`, `tsc_errors: 0`, and raw `perf_metric_source_path` |
| Waterfalls and Suspense | Independent RSC fetches run via `Promise.allSettled` with timeout; heavy views stream under `<Suspense>` |
| Boundary security | Server Actions live in `'use server'` files, verify auth, return union results; client DTOs narrowed and tainted |
| React 19 and compiler | Action hooks preserve draft state (`INV-7`); zero redundant memo hooks when `compiler` is `true`; native `ref` props |
| Bundle and runtime | Leaf imports or dynamic `import()`, `.reduce()` aggregations, decoupled slider state |
| Verification exit | `npx next typegen && npx tsc --noEmit && npm test` exits `0` and `$REACT_RUN_DIR/verification.json` confirms gain |
