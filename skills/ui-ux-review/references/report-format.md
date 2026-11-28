# Scope resolution and audit report format

Resolve blast radius in Step 1 and emit structured two-channel reports in Step 4.

## 1. Diff scope, blast radius, and regression signals

Determine review boundaries from user input or git state:
1. **Explicit target.** When the user specifies a branch, PR, component, or URL, inspect that target directly.
2. **Inferred target.** Otherwise check `git merge-base origin/main HEAD` plus uncommitted changes, or `git status --short` when aligned with `HEAD`. Prompt the user before running a repository-wide scan on a clean tree.
3. **Exclusions.** Skip lockfiles, minified bundles, generated schemas, and vendored assets; record exclusions in `$UXR_RUN_DIR/operate-brief.md`.

A changed file is evidence, not the entire surface:
- Expand 1 hop for modified components (direct consumers, parent layouts, callers).
- Expand 2 hops for shared tokens or primitive inputs (cap consumer inspection at 5 files and record uninspected siblings in the report header).
- Inspect deleted diff lines immediately for stripped `aria-*` labels, focus traps, Enter/Space/Escape handlers, `@container` or responsive wrappers, loading/empty/error fallbacks, and replaced semantic tokens.

## 2. Two-channel findings contract

Keep deterministic violations strictly separated from subjective craft observations:

| Channel | Allowed evidence tags | Blocks merge | Markdown cap | Scope |
| --- | --- | --- | --- | --- |
| `blocking` | `[measured]`, `[operated]` | Yes | 12 | `AA-1` to `AA-33`, WCAG 2.2 AA failures, unrecoverable data loss, production `AS-01` and `AS-02` |
| `advisory` | `[seen]`, `[inferred]`, `[measured]` | No | Unlimited | `AS-03` to `AS-05`, scaffold-waived `AS-01` and `AS-02`, `VIS-01` to `VIS-06`, taste polish |

Every `blocking` finding must cite an exact rule code (`AA-1` to `AA-33`, production `AS-01`/`AS-02`, or WCAG SC), exact `file.ext:line`, and a `[measured]` or `[operated]` probe. Unclassified findings default to `advisory`.

### Scaffold mode waiver (`AS-01` and `AS-02`)

Downgrade `AS-01` and `AS-02` from `blocking` to `advisory` only when both conditions hold:
- Every stub control carries `data-scaffold="true"` and `aria-disabled="true"`.
- Every placeholder route is declared in `SCAFFOLD.md` with target destination and user impact.

A `// TODO` comment alone never waives blocking severity. Production builds require full registration in `ROUTE_MANIFEST.md`.

### Full findings sidecar (`blocking-findings.json`)

Write every detected finding without truncation to `$UXR_RUN_DIR/blocking-findings.json` as a JSON array containing `finding_id`, `rule_code`, `channel`, `severity`, `file`, `line`, `evidence_tag`, and `remediation_patch`.

### Severity mapping and fresh-context verification

Map UI findings into three severity tiers cleanly:
- **Blocker.** Hard-gate violations (`blocking` channel: `AA-1` to `AA-33`, WCAG 2.2 AA contrast or focus ring loss, 320px breakage, CLS, production `AS-01`/`AS-02`, unrecoverable data loss).
- **Warning.** Usability or cognitive regressions (`advisory` or purpose-gate: non-concentric radii, touch reachability gaps, premature validation, missing empty states, `AS-03` to `AS-05`).
- **Nit.** Minor typographic polish, slight spacing imbalance, or microcopy consistency tweaks (`advisory`).

Before issuing a passing sign-off (`Approve`) on complex flows, perform a fresh isolated pass checking the rendered surface directly against active goals so prior edits or drafting bias do not mask subtle regressions.

## 3. Report structure and verdict rules

Write `$UXR_RUN_DIR/report.md` (and sequential copies such as `$UXR_RUN_DIR/audit-001-YYYY-MM-DD.md` when requested for numbered remediation approvals) starting with this mandatory YAML declaration block:

```yaml
evidence_basis:
  measured: []
  operated: []
  seen: []
  inferred: []
uninspected:
  viewports: []
  states: []
  themes: []
```

Never mark unverified viewports, states, or themes as passed from memory. Follow the YAML block with four required headings:

````markdown
## Verdict

- Target scope: `<file path, component, route, or PR identifier>`
- Styling engine: `<Tailwind / CSS Modules / Vanilla CSS>`
- Primary user goal: `<primary user intent and optimal step count>`
- Inspected surfaces: `<count of screens, components, or routes>`
- Findings count: `<total> (<blocker count> Blockers, <warning count> Warnings, <nit count> Nits)`
- Usability projection: `<WCAG 2.2 AA status; TCR risk Low/Medium/High; Cowan/Hick-Hyman profile; Error recovery rating>`
verdict: Approve | Changes Requested

## Findings

### #1. [<Severity> | <blocking|advisory>] <Descriptive Title>
- Location: `<file path>:<line> or <route>`
- Standard violated: `<Rule code, WCAG SC, Heuristic, or Cognitive Law>`
- Evidence tag: `<[measured] | [operated] | [seen] | [inferred]>`
- Projected impact: `<TCR, Lostness, or drop-off impact>`

| Before | After | Why |
| --- | --- | --- |
| `<problematic styling, markup, or copy>` | `<compliant modern implementation>` | `<empirical mechanism or standard>` |

```<language>
// Concrete diff or copy fix in native project syntax
```

## Scope

List inspected routes, expanded consumer hops, excluded files, and explicit uninspected viewports, states, or themes.

## Evidence

Link `$UXR_RUN_DIR/blocking-findings.json`, probe outputs (`scripts/scroll-walk-probe.js`), and screenshots captured under `$UXR_RUN_DIR/screenshots/`.
````

Emit `verdict: Approve` only with zero `blocking` findings and fewer than three non-critical warnings; otherwise emit `verdict: Changes Requested`.
