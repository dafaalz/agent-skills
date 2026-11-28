# Layout, grid systems, macrostructures, and responsive adaptation

Establish asymmetric grid discipline, macrostructure selection (`assets/macrostructures/`), viewport containment, `floating-nav` cross-fade physics, and mobile adaptation (`24x24px` fine / `48x48px` coarse).

## 1. Structural axes, macrostructures, and domain trios

Every page should differ cleanly in structural fingerprint (`macrostructure` + `hero` + `nav` + `footer`, stored in a top CSS comment `/* macrostructure: <name> ... */`, switching to consistency when `DESIGN.md` locks an app). Never repeat centered hero + 3-card equal grid + CTA + 4-col footer, and never fall back unprompted to `Specimen` (editorial only). Pick a named blueprint from `assets/macrostructures/`:
- **Core 10 (default pool for broad briefs).** `01-bento-grid`, `02-long-document`, `03-marquee-hero`, `04-stat-led`, `05-workbench`, `06-conversational-faq`, `07-manifesto`, `08-photographic`, `09-quote-led`, `10-specimen`.
- **Specialized 11-21.** `11-catalogue`, `12-letter`, `13-index-first`, `14-narrative-workflow`, `15-split-studio`, `16-feature-stack`, `17-type-specimen`, `18-portfolio-grid`, `19-map-diagram`, `20-ecosystem-index`, `21-component-playground`.

When the brief leaves shape open, offer 3 categorically distinct shapes fitting the domain instead of guessing: audio/music (`Photographic`, `Quote-Led`, `Letter`), commerce (`Catalogue`, `Photographic`, `Bento Grid`), docs/CLI (`Workbench`, `Long Document`, `Component Playground`), SaaS (`Bento Grid`, `Workbench`, `Stat-Led`), agency (`Portfolio Grid`, `Split Studio`, `Index-First`), personal (`Long Document`, `Letter`, `Index-First`), food (`Photographic`, `Long Document`, `Catalogue`), fintech (`Stat-Led`, `Workbench`, `Long Document`), manifesto (`Manifesto`, `Quote-Led`, `Stat-Led`), conference (`Marquee Hero`, `Manifesto`, `Photographic`). On B2B SaaS marketing pages keep real prices, role+company quotes (never "Jane Doe"), conversational FAQs, and `>= --space-3xl` section spacing.

## 2. Spacing scales, CSS Grid/Subgrid, and container queries

Use a 4pt base scale (`--space-3xs: 0.125rem` [2px], `2xs: 0.25rem` [4px], `xs: 0.5rem` [8px], `sm: 0.75rem` [12px], `md: 1rem` [16px], `lg: 1.5rem` [24px], `xl: 2.5rem` [40px], `2xl: 4rem` [64px], `3xl: 6rem` [96px], `4xl: 9rem` [144px]) with container `gap` for siblings instead of collapsing child margins or bare tag selectors (`section`, `article`). Keep named z-index tiers: `--z-base: 1`, `--z-raised: 10`, `--z-dropdown: 100`, `--z-sticky: 200` (with `--z-sticky-nav: 300`), `--z-modal: 400`, `--z-toast: 500`, `--z-tooltip: 600` (never `z-index: 9999`).

- **CSS Grid & Subgrid.** Use `grid-template-rows: subgrid;` so sibling cards align across varied headline lengths; declare `minmax(0, 1fr)` (never bare `1fr`) on image tracks (`grid-template-columns: repeat(auto-fit, minmax(280px, 1fr))` or balanced asymmetric `1.2fr 1fr 0.8fr`).
- **Container queries (`@container`).** Scope portable components via `container-type: inline-size` + `inline-size: 100%; min-inline-size: 0;` (never directly on a `subgrid` parent, and never housing un-portaled fixed popovers).
- **Concentric radii & page clipping.** Enforce `R_inner = max(0px, calc(outer - padding - border))`. Put `overflow-x: clip;` on both `html` and `body` (never `overflow-x: hidden`, which breaks `position: sticky` and clips focus rings) so intentional edge bleeds never trigger horizontal scrollbars.
- **Section heads & alignment.** Flatten every eyebrow+heading pair into one vertical column (`54` gate overrides structural parity requests); align heading alignment coherently with content rather than stranding `margin-inline: auto` heads over left-flush grids.
- **Extraction discipline.** Before extracting reusable tokens or primitives across an app, confirm patterns repeat `>= 3` times with identical intent, avoid premature abstraction, and delete migrated legacy duplicates.

## 3. Floating nav morph (`N10`) and scroll discipline

Render one `<header class="nav"><div class="nav__inner">...</div></header>` where outer `.nav` owns resting full-width styling and `.nav__inner` owns scrolled pill styling:
1. Keep outer total height constant across states (`--banner-height`) so page content never jumps; drop visuals via `transform: translateY(12px)`, never animated `top` or `margin-top`.
2. Explicitly transition every shared outer visual (`background-color`, `border-block-end-color`, `backdrop-filter: blur(0)`) to neutral when `.is-floating` activates so no blurred strip lingers behind the pill.
3. Drive all transitioning properties off one curve (`~520ms cubic-bezier(0.16, 1, 0.3, 1)`), toggled once per threshold crossing (`scrollY >= 60-80px`) inside a `{ passive: true }` + `requestAnimationFrame` boolean-flip guard.

## 4. Responsive adaptation, mobile collapse, and i18n

Verify every page visually at `320px`, `375px`, `414px`, and `768px` (up to `1920px`) using mobile-first `min-width` queries in `rem` (`40rem`, `60rem`, `90rem`) and `clamp()`:
- **Zero scroll / zero wrap.** Set `overflow-wrap: anywhere; min-width: 0` on display headings, keep `white-space: nowrap` and short labels (`"Start free"`, `"Read docs"`) or sheet collapse on buttons/nav links, collapse theme `.section__head` grids to `1fr` below `48rem`, keep radio-tab inputs in flow or `focus({ preventScroll: true })`, and offset secondary `sticky` elements to `top: var(--banner-height)`.
- **Dynamic viewports & safe areas.** Use `min-h-[100dvh]` / `min-h-svh` (never `100vh` or `width: 100vw`) and add `viewport-fit=cover` + `padding-bottom: max(1rem, env(safe-area-inset-bottom))`.
- **Pointer targets & sticky chrome.** Require `>= 24x24px` (`size-6`) fine pointer minimums (WCAG 2.2 SC 2.5.8) and `>= 48x48px` (`@media (pointer: coarse)`, `>= 8px` gap, `>= 24px` center-to-edge clearance); isolate hover effects in `@media (hover: hover) and (pointer: fine)`; cap sticky bars at `max-height: 20svh` so mobile virtual keyboards stay visible. Convert wide data tables cleanly to cards or progressive disclosure on narrow viewports.
- **Logical CSS & localization.** Use `margin-inline-start`, `padding-block`, `pe-*`, `end-*` instead of physical directions, reserving `30-40%` width headroom for longer translations.
