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

Calibrate four numerical dials (1 to 10) before drafting layouts or tokens; when `DESIGN.md` is absent, activate the labeled Inferred Direction Contract (`R-37`) defaulting to Creativity 4, Density 3, Variance 3, and Motion 2 for brownfield, Audit and restyle, or Operate runs, while keeping expressive greenfield defaults (Creativity 8, Density 4, Variance 7, Motion 6) on Persuade and Experience landing pages so hero display scale and tonal conviction stay bold:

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
2. Honor explicit look, mood, era, or restraint requests wholeheartedly; when open, derive palette, contrast, and rhythm from the subject's real materials, environment, and audience. Classify opening format fit so news, blogs, dashboards, analytics consoles, docs, indexes, utility tools, and resumes open directly into live content with zero marketing hero banner.
3. Calibrate the 5-line direction matrix (`Product`, `Character`, `World`, `Moments`, `Signature`) and 4 dials (`R-37`), overriding Variance to 2 for uniform grids.
4. Draft a compact spatial ASCII wireframe and record dials, opening format, dependencies, and wireframe in `$FED_RUN_DIR/direction-brief.md`.

Completion criterion. `$FED_RUN_DIR/direction-brief.md` exists on disk with verified `package.json` dependencies, opening format classification, calibrated dial values, and a spatial ASCII wireframe.

### Step 2. Token locking and typography setup

Declare structured tokens before styling components:

1. Respect established host framework tokens on brownfield codebases; on greenfield builds load a preset from `assets/themes/` or define an OKLCH palette per `references/tokens-and-color.md` across a wide spectrum (chromatic color-blocking, deep roast/forest/ink/marine darks, cool architectural stone or silver, sunlit pastels, crisp gallery light, or Zinc/Slate app neutrals; never `#000000`, never default warm beige/terracotta or dark-slate/neon-purple unless requested) with `>= 4.5:1` WCAG AA muted text and one deliberate accent below 80% saturation.
2. Cap project typography at 2 font families (1 versatile sans across weights or a purposeful 2-font pairing via `<link rel="preconnect">`, `@font-face`, or `next/font`). Lock at most 3 body font sizes (`--text-heading`, `--text-body`, `--text-sm`, allowing a 4th compact step only for explicitly requested dense dashboards or multi-column tables); keep hero display `<h1>` and navbar brand wordmark exempt while banning `< 13px` (`0.8125rem`) text above the fold.
3. Keep upright roman headings, consistent body size across all paragraphs and lists, sentence-case UI labels and table headers, `text-balance`, `text-pretty`, and `tabular-nums` on the body font for prices, timers, and counts instead of a 3rd monospace font (reserve monospace strictly for code, documentation, or terminal tools).
4. Enforce `@layer ds-base, ds-preset, ds-utilities;` with `--agentfx-sem-*` namespaced tokens; never emit `--color-*: initial`. Reserve `--agentfx-line-height` strictly for skeleton `block-size` math with explicit length units (`1.5rem`), and keep prose typography `line-height` unitless (`1.5` or `--line-height-body: 1.5`). Import skill CSS before host Tailwind or wrap host CSS in an explicit `@layer`.
5. If touching `DESIGN.md` or root tokens, persist explicit user approval to `$FED_RUN_DIR/token-approval.md` before writing.

Completion criterion. Token definitions exist in the target stylesheet using `--agentfx-sem-*`, `@layer ds-base, ds-preset, ds-utilities;`, at most 2 font families, and at most 3 body font-size steps (4 only for requested dense tables/dashboards), and `$FED_RUN_DIR/token-approval.md` exists whenever global tokens changed.

### Step 3. Layout synthesis and component assembly

Build semantic, responsive components honoring all contracts:

1. Keep desktop navigation on a single compact line with a brand wordmark noticeably stronger than menu links. On hero-led pages, bleed the hero surface, image, or gradient to `y = 0` behind a borderless header bar, add clean surface separation plus `scroll-padding-top` and `scroll-margin-top` (`calc(var(--banner-height) + 1.5rem)`) once scrolled so floating or fixed headers never slice underlying links, abandon the generic 50/50 split hero template, pair bold non-split hero composition (`clamp(3.5rem, 7.5vw, 8rem)`) with at most 1 to 2 short supporting lines (`<= 25` words) and one primary CTA, and omit any bottom hero KPI/spec strip.
2. Construct multi-column layouts with CSS Grid, `grid-rows-subgrid` card alignment, `min-h-[100dvh]` or `min-h-svh`, `@container` modularity, and concentric radii `max(0px, calc(outer - padding - border))`. Start sections directly with `<h1>` or `<h2>` (zero pre-heading eyebrows or decorative non-interactive chips/badges/tags), cap marketing and content sections at one primary CTA button, use non-button selection controls (segmented toggles, tabs, radios, switches, `<select>`, direct canvas) for mode/filter/size choices, and sustain opening visual craft all the way to the footer.
3. Wire all 8 states (default, hover, focus-visible, active, disabled, loading skeletons, inline `onBlur`/`onInput` validation error, success/empty) per `references/states-and-resilience.md`.
4. Enforce `24x24px` (`size-6`) fine-pointer minimums, `48x48px` coarse-pointer targets (`@media (pointer: coarse)` with `>= 8px` gap and `>= 24px` center-to-edge clearance), and forced-colors-safe `2px solid` `:focus-visible` outlines (`outline-transparent` fallback if pairing rings).
5. Keep interactive transitions brisk (`140ms` to `240ms`, ease-out such as `cubic-bezier(0.22, 1, 0.36, 1)`, never `ease-in` on entrances or `transition: all`) restricted to `transform`, `opacity`, and `clip-path` with `@media (prefers-reduced-motion: reduce)` fallbacks; keep scrolling native on utility tools, news feeds, recipes, data views, and sidebars, and delegate spring physics or choreography to `ui-motion`. In Audit and restyle mode, run 9-pass redlines strictly behind `references/component-contract-firewall.md`.

Completion criterion. Target component files compile cleanly with responsive grids, single-line nav, complete interactive state markup, `2px solid` focus outlines, explicit transition properties, and zero modified props, hooks, or event handlers outside target markup and styles.

### Step 4. Verification and delivery gate

Validate output mechanically and visually before completing the turn:

1. Check opening format fit, 2-family and 3-size body typography discipline, zero pre-heading eyebrows or decorative badges/tags, benefit-led headlines without `<br><em>` splits, zero em-dashes or spaced en-dashes in generated HTML/JS copy (preserving user-supplied text verbatim), mobile reflow at `320px`, `375px`, `390x844`, `414px`, and `768px` (sticky chrome `<= 20svh`), CLS explicit dimensions, and LCP single hero preload.
2. When browser or screenshot tools are available, serve over a local dev or HTTP server so web fonts and assets load, capture desktop opening viewport, scrolled below-the-fold sections at true desktop viewport height, and `390x844` mobile views into `$FED_RUN_DIR/media/`, inspect the screenshots directly (single-line nav, scrolled header separation, zero text/visual collisions, sustained 3-size body hierarchy to footer, zero horizontal overflow or clipped display words), and apply fixes in one focused pass.
3. Run `references/workflow-and-redline.md` slop checks (checks 1 to 8) and record click-through verification (`R-35`) to `$FED_RUN_DIR/verification-log.json` for controls in `ROUTE_MANIFEST.md`.
4. In Audit and restyle mode, write `$FED_RUN_DIR/audit-report.md` and keep optional Playwright or `ffmpeg` captures strictly inside `$FED_RUN_DIR/media/` (`R-40`).

Completion criterion. `$FED_RUN_DIR/verification-log.json` (and `$FED_RUN_DIR/audit-report.md` in Audit and restyle mode, plus viewport captures in `$FED_RUN_DIR/media/` when browser tools are available) exists on disk, and `python3 "${RAS_SKILL_DIR:-skills/review-a-skill}/scripts/lint_code.py" "$FED_TARGET_DIR"` exits with status `0`.

## Core disciplines

- **Typography.** On Operate views, default display headings and KPI numerals to weight `400` and body/UI controls to `400` to `500` instead of uniform `600` bold. Cap projects at 2 font families (1 versatile sans or intentional 2-font pairing; avoid defaulting every creative brief to display serif plus generic sans or adding a 3rd monospace font for prices/timers/counts; use `tabular-nums` on body font unless building code, docs, or terminal tools). Lock at most 3 body font sizes (4 only for requested dense tables/dashboards; hero `<h1>` and navbar brand wordmark exempt), keep all body paragraphs and lists at one scale, enforce `>= 13px` (`0.8125rem`) above the fold, use sentence case for UI labels and table headers, cap body measure at `<= 65ch`, and tighten display tracking (`-0.02em` to `-0.05em`).
- **Color and elevation.** Derive palettes from the subject's materials and environment across a wide spectrum (chromatic color-blocking, deep roast/forest/ink/marine darks, architectural stone/silver, sunlit pastels, crisp gallery light, or Zinc/Slate app neutrals), step OKLCH lightness with `color-mix` in `oklch` (`5%` to `15%` accent), reserve extra status colors for real semantic state, and reject stacked white opacity overlays, dark-slate neon purple glow, or formulaic beige-and-terracotta templates unless requested.
- **Honest assets, copy, and chrome.** Skip decorative photos in dense workspaces; generate project-relative custom visuals (one unique visual per item, matching container aspect ratios) or craft bespoke inline SVGs/CSS/Canvas/user assets, never guessing external image URLs or hardcoding local paths. Use one SVG icon library instead of unicode emojis; start sections directly with `<h1>`/`<h2>` (zero eyebrows, decorative non-interactive chips/badges/tags of any shape, `01`/`02`/Roman prefixes, fake `"LIVE"`/`"SCROLL"` cues, rotated edge text, or hero bottom spec strips); lead headings with user benefits instead of raw specs, keep headlines whole without `<br><em>` splits, and omit em-dashes or spaced en-dashes from generated HTML/JS copy.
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
| FED-9 | Synthetic AI chrome | Adds eyebrows, decorative chips/badges, `01`/`02`/Roman counters, fake `"LIVE"`/`"SCROLL"` cues, rotated edge text, or hero bottom spec strips | Signals generic AI template slop and clutters hierarchy (`C-5`) | Start sections directly with `<h1>`/`<h2>`, use plain typographic metadata, and keep real domain artifacts |
| FED-10 | Unlabeled generic fallback | Defaults silently to generic styling when `DESIGN.md` is missing | Violates `AS-05` and `R-37` intentionality | Emit labeled `[INFERRED]` direction contract with restrained defaults |
| FED-11 | Hero format mismatch | Forces a `100vh` marketing hero onto content/workspace formats or ships a 50/50 split hero with bottom KPI bar | Buries live content or traps `<h1>` inside a repetitive half-width template | Open content/workspace views directly into live content; use bold non-split hero compositions (`<= 25` words) when earned |
| FED-12 | Type and control sprawl | Exceeds 2 font families, exceeds 3 body font sizes, puts `< 13px` text above the fold, or builds button walls and nested card cages | Fractures visual hierarchy and turns mode selection into cluttered borders | Cap at 2 fonts and 3 body sizes (`tabular-nums`), use one primary CTA per section, and use segmented/radio/tab/select controls |
| FED-13 | Viewport-duplicate CTA and tab clipping | Places a second primary CTA inside a tab body alongside a sticky footer CTA or ships fixed-height shells without capturing every tab | Creates competing primary buttons in one viewport and silently clips lower rows in non-default tabs | Keep one primary CTA visible per viewport across body and sticky chrome, and inspect every tab at the exact default window height |
| FED-14 | Undefined CSS class reference | Uses a class in HTML/JS (`class=`/`className`) with no matching CSS rule | Falls back to unstyled native control (e.g. white button with light text) | Audit all HTML/JS `class=` and `className` tokens against defined CSS selectors |
| FED-15 | Slop glyph and weight inflation | Emits thick colored side-stripes, middle-dot meta chains, trailing arrow glyphs inside buttons, or uniform SemiBold `600` across Operate views | Signals generated template styling and flattens hierarchy | Use `400` to `500` weights in Operate views, separate fields with columns or spacing, restrict icons to meaningful controls, and use subtle surface shifts without thick side-stripes |
| FED-16 | Uninspected programmatic renders | Trusts generator exit code `0` without inspecting rendered images for text clipping, default opaque fills, or shifted vector bounds | Ships clipped labels, obscured overlays, and misaligned charts | Export and inspect every generated frame, pass explicit transparent fills (`none`), normalize vector path origins, and run a fresh-context visual critique before completion |

## Boundary isolation

Apply styling exclusively to target component markup, CSS, and design tokens. Never modify component props, React state hooks, event handler signatures, backend API contracts, database schemas, or `references/`. Confine audit reports, verification logs, and media captures strictly to `$FED_RUN_DIR`.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Opening format and hero | Content/workspace formats open directly into live content; hero-led pages bleed to `y = 0` with non-split composition, `<= 25` words, one CTA, and zero bottom KPI strip |
| Direction and tokens | `$FED_RUN_DIR/direction-brief.md` records packages, dials (`R-37`), and wireframe; `--agentfx-sem-*`, `@layer`, zero `#000000`, zero `--color-*: initial` |
| Typography discipline | At most 2 font families (`tabular-nums` over 3rd mono), at most 3 body sizes (4 only for dense tables/dashboards), uniform body/list scale, sentence-case labels/headers, zero `< 13px` above fold |
| Layout, clutter, and chrome | Single-line nav with strong wordmark, CSS Grid/Subgrid, concentric radii, zero eyebrows, zero decorative chips/badges/tags, zero `01`/Roman prefixes or fake telemetry, one CTA per section, non-button selection controls, zero card-in-card nesting |
| Accessibility and states | `24x24px` fine / `48x48px` coarse targets, `2px solid` focus outlines, `FED-CM-TARGET-HIGHLIGHT`, all 8 states wired, explicit asset dimensions and project-relative or bespoke visuals |
| Copy and motion hygiene | Benefit-led headings without `<br><em>` splits, zero em-dashes or spaced en-dashes in generated HTML/JS, explicit transition properties (`140ms` to `240ms` ease-out), `prefers-reduced-motion` honored |
| Visual critique and gates | Desktop opening, scrolled below-the-fold, and `390x844` mobile screenshots inspected (when browser tools exist); `verification-log.json` written; `lint_code.py` exits `0` |
