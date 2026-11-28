---
name: frontend-design
description: Use when creating, styling, or restructuring web interfaces, landing pages, design tokens, UI components, responsive layouts, or UI state resilience. Don't use for UX and WCAG audits (use ui-ux-review), animations or physics (use ui-motion), live sandboxes (use prototype), RTL or locale tooling (use i18n), React render profiling (use react), or implementation plans (use writing-plans).
---

# Frontend design

Author intentional visual interfaces, establish deterministic token architectures, and eliminate default AI styling tropes while preserving component contracts.

<HARD-GATE>
Write-Target Boundary. Declare `FED_RUN_ID` before Step 1 and store all run artifacts under `$FED_RUN_DIR` (defaulting to `.agents/state/frontend-design/$FED_RUN_ID`). Modify only markup, CSS, and design tokens inside the target component directory. Never alter component props, state hooks, side effects, event handlers, API wiring, or `references/`. Any edit to `DESIGN.md` or global root tokens requires explicit user approval recorded in `$FED_RUN_DIR/token-approval.md`.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Greenfield mode (default).** Execute Steps 1 through 4 in sequence to build net-new interfaces, tokens, and responsive components.
- **Audit and restyle mode.** Run Step 1 with 3-pass preflight verification and 5-line direction calibration from `references/workflow-and-redline.md`, ingesting `$UXR_REPORT_PATH` when supplied by `ui-ux-review`. Execute component-scoped 9-pass redline refactoring (`R-39`) in Step 3 behind `references/component-contract-firewall.md`. Store optional captures in `$FED_RUN_DIR/media/` and emit `$FED_RUN_DIR/audit-report.md` in Step 4.

## Reference quick routing

Load reference manuals strictly on demand. Static blueprints and preset catalogs live offline in `assets/components/`, `assets/macrostructures/`, `assets/themes/`, and `assets/genres/` for direct lookup without polluting `references/`:

| Domain | Reference module | Load trigger |
|---|---|---|
| Workflow, dials, and 9-pass redline | [references/workflow-and-redline.md](references/workflow-and-redline.md) | Load for direction matrix, Inferred Direction Contract (`R-37`), 9-pass redline (`R-39`), and delivery log (`R-35`) |
| Tokens, color, and typography | [references/tokens-and-color.md](references/tokens-and-color.md) | Load for OKLCH scales, `DESIGN.md` templates, Tailwind v4 `@layer`, and `--agentfx-sem-*` tokens |
| Layout and responsive systems | [references/layout-and-responsive.md](references/layout-and-responsive.md) | Load for CSS Grid, Subgrid, `@container`, viewport stability, sticky occlusion, and mobile collapse |
| Style presets and surfaces | [references/style-presets-and-surfaces.md](references/style-presets-and-surfaces.md) | Load for aesthetic presets, genre summaries, purpose gates, and artistic effect dose caps |
| Assets, hero media, and copy | [references/assets-and-copy.md](references/assets-and-copy.md) | Load for LCP/CLS/INP asset budgets, hero enrichment tiers, and honest copy integrity (`C-5`) |
| Component mechanics and libraries | [references/component-mechanics.md](references/component-mechanics.md) | Load for target sizing, `FED-CM-TARGET-HIGHLIGHT`, composite targets, native dialogs, and vetted packages |
| Component contract firewall | [references/component-contract-firewall.md](references/component-contract-firewall.md) | Load in Audit and restyle mode to protect props, hooks, and handlers (`R-39`) |
| UI states and resilience | [references/states-and-resilience.md](references/states-and-resilience.md) | Load for 8 UI states, skeleton loaders, empty states, form draft recovery, and `AbortController` retries |
| Creative WebGL and GSAP | [references/creative-motion-webgl.md](references/creative-motion-webgl.md) | Load for Three.js, GSAP, canvas glyph treatments, and progressive enhancement; route UI springs to `ui-motion` |
| Visual anti-pattern catalog | [references/anti-patterns.md](references/anti-patterns.md) | Load for `FED-AP-TRIGGER-CLEARANCE` and visual AI trope elimination |

## Baseline dial calibration

Calibrate four numerical dials (1 to 10) before drafting layouts or tokens; when `DESIGN.md` is absent, activate the labeled Inferred Direction Contract (`R-37`) defaulting to Creativity 4, Density 3, Variance 3, and Motion 2:

| Dial | Default | Low (1 to 3) | Mid (4 to 7) | High (8 to 10) |
|---|---|---|---|---|
| Creativity | 8 | Minimal monochrome, strict conventions | Balanced personality, subtle accents | Expressive editorial, asymmetry |
| Density | 4 | Airy gallery whitespace, wide gaps | Balanced application spacing | Dense cockpit, 1px borders, tabular mono |
| Variance | 8 | Symmetrical grids, uniform cards | Subtle offsets, mixed ratios | Asymmetric masonry (override to 2 for pricing or catalogues) |
| Motion | 6 | Static hover transitions | Smooth easing, subtle entrances | Delegate coordinated springs and morphs to `ui-motion` |

Run four positioning checks before locking styles:
1. **Narrative role.** Classify each section as hero, transition, data display, pull-quote, or closing action.
2. **Viewing distance.** Size typography and density for mobile hand-held, desktop, or large displays.
3. **Visual temperature and capacity.** Align palette temperature and confirm real content fills every slot without empty cards.
4. **Direction contract.** Verify `DESIGN.md` exists or emit a labeled `[INFERRED]` draft contract (`R-37`, `AS-05`).

## Workflow

Bind run-scoped state paths once before Step 1 and keep the same `FED_RUN_ID` across all steps:

```zsh
FED_RUN_ID="${FED_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
FED_RUN_DIR="${FED_RUN_DIR:-.agents/state/frontend-design/$FED_RUN_ID}"
mkdir -p "$FED_RUN_DIR/media"

```

### Step 1. Environment audit and direction calibration

Inspect `package.json`, Tailwind or CSS config, `DESIGN.md`, and `ROUTE_MANIFEST.md` before writing markup:

1. Inventory installed UI and icon packages so zero uninstalled imports enter code.
2. Calibrate the 5-line direction matrix (`Product`, `Character`, `World`, `Moments`, `Signature`) and 4 dials (`R-37`), overriding Variance to 2 for uniform grids.
3. Draft a compact spatial ASCII wireframe and record dials, dependencies, and wireframe in `$FED_RUN_DIR/direction-brief.md`.

Completion criterion. `$FED_RUN_DIR/direction-brief.md` exists on disk with verified `package.json` dependencies, calibrated dial values, and a spatial ASCII wireframe.

### Step 2. Token locking and typography setup

Declare structured tokens before styling components:

1. Load a preset from `assets/themes/` or build an OKLCH scale per `references/tokens-and-color.md` using Zinc or Slate neutrals (never `#000000`) and at most one accent below 80% saturation.
2. Lock display, body, and monospace families with upright roman headings, `text-balance`, `text-pretty`, and `tabular-nums` on all numeric data.
3. Enforce `@layer ds-base, ds-preset, ds-utilities;` with `--agentfx-sem-*` namespaced tokens; never emit `--color-*: initial`. Import skill CSS before host Tailwind or wrap host CSS in an explicit `@layer`.
4. If touching `DESIGN.md` or root tokens, persist explicit user approval to `$FED_RUN_DIR/token-approval.md` before writing.

Completion criterion. Token definitions exist in the target stylesheet using `--agentfx-sem-*` and `@layer ds-base, ds-preset, ds-utilities;`, and `$FED_RUN_DIR/token-approval.md` exists whenever global tokens changed.

### Step 3. Layout synthesis and component assembly

Build semantic, responsive components honoring all contracts:

1. Construct multi-column layouts with CSS Grid, `grid-rows-subgrid` card alignment, `min-h-[100dvh]` or `min-h-svh`, `@container` modularity, and concentric radii `max(0px, calc(outer - padding - border))`.
2. Wire all 8 states (default, hover, focus-visible, active, disabled, loading skeletons, inline `onBlur`/`onInput` validation error, success/empty) per `references/states-and-resilience.md`.
3. Enforce `24x24px` (`size-6`) fine-pointer minimums, `48x48px` coarse-pointer targets (`@media (pointer: coarse)` with `>= 8px` gap and `>= 24px` center-to-edge clearance), and forced-colors-safe `2px solid` `:focus-visible` outlines (`outline-transparent` fallback if pairing rings).
4. Keep transitions restricted to `transform` and `opacity` with reduced-motion fallbacks; delegate spring physics and choreography to `ui-motion`. In Audit and restyle mode, run 9-pass redlines strictly behind `references/component-contract-firewall.md`.

Completion criterion. Target component files compile cleanly with responsive grids, complete interactive state markup, `2px solid` focus outlines, and zero modified props, hooks, or event handlers outside target markup and styles.

### Step 4. Verification and delivery gate

Validate output mechanically before completing the turn:

1. Check mobile reflow at `320px`, `375px`, `414px`, and `768px` (sticky chrome `<= 20svh`), CLS explicit dimensions, LCP single hero preload, and zero fake metrics or unicode UI emojis.
2. Run `references/workflow-and-redline.md` slop checks (`impeccable-delta` checks 1 to 8) and record click-through verification (`R-35`) to `$FED_RUN_DIR/verification-log.json` for controls in `ROUTE_MANIFEST.md`.
3. In Audit and restyle mode, write `$FED_RUN_DIR/audit-report.md` and keep optional Playwright or `ffmpeg` captures strictly inside `$FED_RUN_DIR/media/` (`R-40`).

Completion criterion. `$FED_RUN_DIR/verification-log.json` (and `$FED_RUN_DIR/audit-report.md` in Audit and restyle mode) exists on disk, and `python3 "${RAS_SKILL_DIR:-skills/review-a-skill}/scripts/lint_code.py" "$FED_TARGET_DIR"` exits with status `0`.

## Core disciplines

- **Typography.** Pair high-character sans (Geist, Satoshi, Outfit, Cabinet Grotesk) with mono accents (Geist Mono, JetBrains Mono); avoid unconfigured Inter on greenfield marketing layouts (adopting existing Inter only when configured as the codebase brand font), generic dashboard serifs, single-word headline highlights, and all-caps content labels (allow uppercase `<= 11px` only on table headers, telemetry badges, and `kbd` hints).
- **Color and elevation.** Anchor to Zinc or Slate, use stepped OKLCH lightness and `color-mix` in `oklch` (`5%` to `15%` accent) for surface states, and avoid stacked white opacity overlays, neon glow shadows, or formulaic cream-and-terracotta templates.
- **Honest assets and chrome.** Use Lucide, Phosphor, Radix, or Solar SVGs instead of unicode emojis; omit fake metrics, partner logo walls without proof, `01 / 06` corner counters, animated scroll mice, faux browser chrome, middle-dot metadata bars, and automatic `→` button glyphs.
- **Web vitals.** Declare explicit `width`/`height` or `aspect-*` (CLS), keep handlers lightweight with passive listeners (INP), preload one hero visual with `fetchpriority="high"` and lazy-load below-the-fold media (LCP), and isolate heavy visualization libraries behind dynamic `import()`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| FED-1 | Logic mutation in restyle | Alters component props, hooks, handlers, or API queries during visual restyling | Breaks application state and violates `<HARD-GATE>` | Restrict edits strictly to markup, CSS, and approved tokens |
| FED-2 | Unlayered token collision | Emits bare `--color-*` overrides or `--color-*: initial` outside cascade layers | Breaks Tailwind v4 host tokens and bundler order | Scope tokens under `--agentfx-sem-*` and `@layer ds-base, ds-preset, ds-utilities;` |
| FED-3 | Hardcoded viewport height | Uses `h-screen` or `100vh` on full-height wrappers | Causes mobile address-bar scroll jumps | Use `min-h-[100dvh]` or `min-h-svh` |
| FED-4 | Pinched nested corners | Applies identical `border-radius` to parent and nested child containers | Creates uneven visual corner pinching | Compute inner radius via `max(0px, calc(outer - padding - border))` |
| FED-5 | Displaced trigger clearance | Applies action clearance padding (`pe-*`) on a flex-row trigger root | Pushes trailing flex icons into overlaid action buttons (`FED-AP-TRIGGER-CLEARANCE`) | Keep trigger padding uniform (`px-3`) and apply logical `pe-*` on inner `{children}` wrapper |
| FED-6 | Low-contrast highlight text | Leaves secondary item text on static `text-muted-foreground` during focus | Fails WCAG 1.4.3 contrast on highlighted rows (`FED-CM-TARGET-HIGHLIGHT`) | Pair `group/item` accent fill with `group-focus/item:text-accent-foreground` |
| FED-7 | Unverified package imports | Imports icon or UI libraries absent from `package.json` | Breaks production builds immediately | Verify every package against `package.json` in Step 1 |
| FED-8 | Shadow-only focus ring | Uses `focus-visible:outline-none` relying only on `box-shadow` rings | Focus disappears completely in Windows High Contrast Mode | Keep forced-colors-safe `2px solid` outline (`outline-transparent` fallback when pairing rings) |
| FED-9 | Synthetic AI chrome | Adds `01 / 06` counters, faux browser frames, unicode emojis, or fake metrics | Signals generic AI template slop and breaks `C-5` | Use real domain artifacts, SVG icons, and verified data or explicit placeholders |
| FED-10 | Unlabeled generic fallback | Defaults silently to generic styling when `DESIGN.md` is missing | Violates `AS-05` and `R-37` intentionality | Emit labeled `[INFERRED]` direction contract with restrained defaults |

## Boundary isolation

Apply styling exclusively to target component markup, CSS, and design tokens. Never modify component props, React state hooks, event handler signatures, backend API contracts, database schemas, or `references/`. Confine audit reports, verification logs, and media captures strictly to `$FED_RUN_DIR`.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Direction and wireframe | `$FED_RUN_DIR/direction-brief.md` records verified packages, dials (`R-37`), and ASCII wireframe |
| Tokens and layers | `--agentfx-sem-*`, `@layer ds-base, ds-preset, ds-utilities;`, zero `#000000`, zero `--color-*: initial` |
| Layout and radii | CSS Grid, `grid-rows-subgrid`, `min-h-[100dvh]`/`min-h-svh`, `@container`, concentric radii |
| Accessibility and targets | `24x24px` fine / `48x48px` coarse targets, `2px solid` focus outlines, `FED-CM-TARGET-HIGHLIGHT` |
| States and vitals | All 8 states wired, `tabular-nums`, explicit asset dimensions (CLS), lazy below-fold media |
| Authentic copy and assets | Zero fabricated metrics (`AS-03`), zero unicode UI emojis, zero faux chrome or `01 / 06` counters |
| Firewall and artifacts | Zero prop/hook mutations (`R-39`); `verification-log.json` (`R-35`) written; `lint_code.py` exits `0` |
