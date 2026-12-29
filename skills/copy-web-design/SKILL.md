---
name: copy-web-design
description: Use when reverse-engineering, deconstructing, benchmarking, or replicating web designs, design tokens, layout structures, animations, or components from URLs or screenshots. Don't use for greenfield UI styling without a reference (use frontend-design), backend architecture (use codebase-design), or database design (use schema-migration).
---

# Copy web design

Reverse-engineer and replicate web designs within legal boundaries by extracting tokens, deconstructing layouts, profiling animations, and writing production code.

<HARD-GATE>
Write-Target Boundary. Read-only against target URLs and external sites. Declare `CWD_RUN_ID` before Phase 1 and write triage state under `$CWD_RUN_DIR` (defaulting to `.agents/state/copy-web-design/$CWD_RUN_ID`). Write replicated code strictly under repository `src/`, `app/`, or `components/` trees after Phase 1 legal triage passes. Never save vendor source to disk, authenticate, bypass paywalls, or reuse authenticated browser sessions. If a page requires authentication, stop and record `target_ineligible: authentication` in `$CWD_RUN_DIR/legal-triage.md`.
</HARD-GATE>

## Modes

Declare one operating mode before Phase 1:
- **Synthesis mode (default).** Execute Phases 1 through 5 sequentially to deconstruct DOM structure, tokens, and motion curves into production components.
- **Audit mode.** Execute Phases 1 through 4 read-only to extract design tokens, typography scales, and motion curves into `$CWD_RUN_DIR/` without modifying application source files.

## Reference quick routing

| Phase or topic | Reference module | Load trigger |
|---|---|---|
| Legal doctrines, AFC test, clean-room protocol | [references/legal-and-ethics.md](references/legal-and-ethics.md) | Load in Phase 1 before inspecting vendor HTML or stylesheets |
| OKLCH colors, variable type, fluid clamp scales | [references/visual-tokens-and-typography.md](references/visual-tokens-and-typography.md) | Load in Phase 2 when mapping stylesheets and `extract_tokens.js` output |
| Semantic landmarks, Grid, Subgrid, containers | [references/layout-and-dom-decomposition.md](references/layout-and-dom-decomposition.md) | Load in Phase 3 to replace wrapper divisions with HTML5 landmarks and Grid |
| Animation timelines, easing, scroll, WebGL | [references/motion-and-microinteractions.md](references/motion-and-microinteractions.md) | Load in Phase 4 when profiling compositor transitions and reduced-motion rules |
| CDP extraction, SVG sanitization, CWV, Tailwind | [references/tooling-and-code-synthesis.md](references/tooling-and-code-synthesis.md) | Load in Phase 5 for DOMPurify, SVGO, Lighthouse, and standalone HTML sync |

## Workflow

Bind run-scoped state paths and helper script paths once before Phase 1:

```zsh
CWD_SKILL_DIR="${CWD_SKILL_DIR:-skills/copy-web-design}"
CWD_TOKEN_EXTRACTOR="$CWD_SKILL_DIR/scripts/extract_tokens.js"
CWD_RUN_ID="${CWD_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
CWD_RUN_DIR="${CWD_RUN_DIR:-.agents/state/copy-web-design/$CWD_RUN_ID}"
mkdir -p "$CWD_RUN_DIR"
```

### Phase 1. Legal and ethical triage

Verify target eligibility and isolate abstract functional specifications before reading code:
1. Confirm unauthenticated public access. Strip all narrative marketing copy, brand logos, trademarks, and client photography; record eligibility in `$CWD_RUN_DIR/legal-triage.md`.
2. Establish clean-room isolation by documenting wireframe regions and interaction flows without copying vendor minified bundles.
3. Replace target brand identity, color trademarks, and logos with authentic project SVG or PNG assets instead of CSS silhouettes or placeholder boxes.

Completion criterion. `$CWD_RUN_DIR/legal-triage.md` exists on disk listing wireframe regions, user flows, and replacement asset requirements with zero vendor copy or trade dress.

### Phase 2. Visual tokens and typography ingestion

Extract custom properties via `$CWD_TOKEN_EXTRACTOR` in the browser console (`references/tooling-and-code-synthesis.md` covers CDP automation):
1. Inspect source stylesheets and DOM rules directly rather than estimating values from screenshots.
2. Convert primary, neutral, and accent hex colors to OKLCH Display P3 definitions and derive hover/active states via `color-mix()`.
3. Inspect `@font-face` variable axes (`wght`, `wdth`, `slnt`, `opsz`), measure heading sizes at 320px and 1280px viewports for `clamp()` formulas, extract base spacing (4px or 8px), and record chromatically tinted umbra and penumbra shadows.

Completion criterion. `$CWD_RUN_DIR/tokens.md` defines verified OKLCH colors, variable font rules, fluid `clamp()` scales, spatial patterns, and elevation tiers.

### Phase 3. Structural layout decomposition

Deconstruct the DOM tree into semantic HTML5 landmarks (`<header>`, `<nav>`, `<main>`, `<article>`, `<section>`, `<aside>`, `<footer>`), CSS Grid `grid-template-areas`, CSS Subgrid card alignment, `@container` (`container-type: inline-size`) component rules, and explicit `aspect-ratio` properties on media.

Completion criterion. Component skeleton verified in the Accessibility Tree with semantic landmarks and zero media layout shift.

### Phase 4. Motion and physics deconstruction

Profile Chrome DevTools animation timelines at 10% speed (`Cmd + Shift + P` -> `Show Animations`), enforce `150ms` to `250ms` functional UI transitions (`scale(0.97)` over `100ms` to `140ms` on active press), profile Lenis/GSAP/CSS scroll dynamics with `Cmd + F` working, confirm zero Paint Flashing outside `transform` and `opacity`, and map `prefers-reduced-motion: reduce` to opacity fades.

Completion criterion. Recorded cubic-bezier values, zero main-thread paint flashes, and verified reduced-motion fallbacks.

### Phase 5. Code synthesis and quality gates (`Synthesis` mode only)

Synthesize into Next.js/React 19 with Tailwind v4 `@theme` and Radix UI, or pure semantic HTML5 and modern CSS:
1. Sanitize inline SVGs with DOMPurify and SVGO using `currentColor`, then verify Axe-core accessibility, focus traps, `:focus-visible`, and Lighthouse CWV metrics.
2. When exporting standalone single-file HTML mirrors, load matching public CDN scripts (such as Lenis and GSAP), compute indicator rects via `offsetLeft`/`offsetTop`/`offsetWidth`/`offsetHeight` on resize, guard modal scroll with `data-lenis-prevent="true"` plus `lenis.stop()`/`lenis.start()`, execute edits only via quoted heredocs (`python3 << 'EOF'`), and verify extracted script blocks with `node -e` parsing.

Completion criterion. Production components and any standalone HTML mirror pass Axe-core accessibility checks, Lighthouse CWV budgets, and `node -e` syntax checks with exit status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| CWD-1 | Protected target scraping | Inspects authenticated routes or copies vendor bundles and copy | Violates clean-room boundaries and intellectual property | Halt on auth gates in `$CWD_RUN_DIR/legal-triage.md` and write clean-room specs |
| CWD-2 | Screenshot pixel guessing | Estimates colors, spacing, and fonts solely from screenshots | Produces drift in OKLCH hues, line heights, and shadows | Run `$CWD_TOKEN_EXTRACTOR` and inspect computed CSS rules directly |
| CWD-3 | Nested 12-col divitis | Wraps regions in non-semantic grids and duplicate responsive DOM | Breaks Accessibility Tree navigation and card alignment | Map HTML5 landmarks, CSS Grid areas, Subgrid, and `@container` queries |
| CWD-4 | Main-thread layout animation | Animates `top`, `left`, `width`, or height without reduced-motion rules | Triggers Paint Flashing, jank, and vestibular hazards | Restrict transitions to `transform` and `opacity` with opacity fallbacks |
| CWD-5 | Unescaped JS interpolation | Mutates JS templates inside unquoted double-quoted shell strings | Corrupts `${...}` expressions and standalone HTML scripts | Use quoted `python3 << 'EOF'` heredocs and check scripts with `node -e` |

## Boundary isolation

Confine replication strictly to client-facing layout, CSS tokens, and component UI inside `src/`, `app/`, or `components/`, plus triage state in `$CWD_RUN_DIR/`. Never modify backend API controllers, database schemas, server environments, or data access layers.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Legal bounds | Zero scraped copy, logos, or vendor bundles; `$CWD_RUN_DIR/legal-triage.md` passes |
| Token accuracy | OKLCH colors, `clamp()` scales, base grid, and shadow tiers verified from stylesheets |
| DOM and stability | HTML5 landmarks, Grid/Subgrid, and explicit `aspect-ratio` with zero CLS |
| Motion budgets | `<= 250ms`, compositor-only (`transform`, `opacity`), and `prefers-reduced-motion` |
| Standalone and quality | CDN parity, `lenis` modal containment, `node -e` exit `0`, Axe-core and CWV clean |
