# Layout, typography, color contrast, and responsive inspection

Audit spatial 8pt grids, intrinsic CSS Subgrid and container queries, optical alignment, typographic readability, APCA/WCAG color architecture, CLS mitigation, and responsive touch interaction.

## 1. Spatial systems and intrinsic CSS layout

Apply a soft 8pt spacing scale (`4px` micro, `8px` atomic, `12px` optical, `16px` card padding, `24px` group gap, `32px` gutter, `48px` section mobile gap, `64px` desktop rhythm) rather than rigid pixel-grid locking. Preserve the nested proximity bound across all containers:

`Outer Section Spacing > Card Gap >= Container Padding > Internal Item Gap`

Eliminate negative-margin column hacks (`margin-inline: -8px`) in favor of `display: flex` or `display: grid` with `gap`. Use logical CSS properties (`margin-inline`, `padding-block`, `inset-inline`) instead of physical left/right offsets so LTR and RTL layouts behave identically.

### Subgrid, container queries, and aspect ratio CLS guards

Inherit parent row tracks with `grid-template-rows: subgrid;` so sibling cards align headers, bodies, and footers without fixed heights. Bind reusable component breakpoints to parent width with `@container` instead of viewport `@media` queries (never place `container-type` directly on an element declaring `grid-template-columns: subgrid`), and reserve media frames with `aspect-ratio` or explicit `min-height` skeletons to eliminate CLS:

```css
.card-slot {
  container-type: inline-size;
  container-name: card-container;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.5rem;
}

.card {
  display: grid;
  grid-template-rows: subgrid;
  grid-row: span 3;
  gap: 0.75rem;
}

@container card-container (min-width: 480px) {
  .product-card {
    display: grid;
    grid-template-columns: 200px 1fr;
    gap: 1.5rem;
  }
}

.media-box {
  inline-size: 100%;
  block-size: auto;
  aspect-ratio: 16 / 9;
  object-fit: cover;
}
```

### Optical balancing

- Offset directional asymmetric icons (play triangles, arrows) `1px` to `2px` visually toward balance inside circular or pill wrappers.
- Overshoot circular badges `1px` to `2px` larger than neighboring rectangular badges so perceived visual weight matches.
- Align mixed-size inline text rows using `align-items: baseline;` instead of vertical `center`.
- Size horizontal button padding 1.5x to 2x vertical padding (`8px 16px` or `12px 24px`) so uppercase labels do not feel pinched.

## 2. Typography, scale, and rendering mechanics

Keep body measure between `45` and `75` characters per line (`66ch` optimal, `80ch` WCAG 1.4.8 ceiling) via `max-inline-size: 65ch;`. Apply `text-wrap: balance;` on display headings, `text-wrap: pretty;` on body paragraphs, and `text-align: start;` instead of un-hyphenated justified text.

Size progression follows modular intervals (`Size_n = Base_Size * Ratio^n`: `1.200` Minor Third dense data, `1.250` Major Third general UI, `1.333` Perfect Fourth marketing, `1.618` Golden Ratio display):

```css
html {
  font-size: 100%;
  font-synthesis: none;
}

body {
  font-size: clamp(1rem, 0.9167rem + 0.4167vw, 1.25rem);
  line-height: 1.5; /* Unitless always; 1.45-1.6 body, 1.35-1.45 labels, 1.1-1.25 >=32px headings */
}

.numeric-data {
  font-variant-numeric: tabular-nums;
  font-feature-settings: "tnum" 1;
}
```

Reject `font-display: block` (FOIT). Preload critical WOFF2 variable fonts (`font-weight: 100 900; font-display: swap;`), use `font-display: optional` for decorative faces, and declare `@font-face` fallback overrides (`ascent-override`, `descent-override`, `size-adjust`) to suppress FOUT shift.

## 3. Color systems, APCA/WCAG contrast, and forced colors

Validate both WCAG 2.1 luminance ratios (`>= 4.5:1` body, `>= 3:1` large text >=24px or >=18.67px bold and UI components) and perceptual APCA lightness contrast (`>= Lc 75` to `Lc 90` body, `>= Lc 60` headings, `>= Lc 45` icons/controls) to account for dark-mode halation on thin light strokes.

### Three-tier DTCG tokens and OKLCH elevation

Isolate primitive (`--primitive-*`), semantic (`--color-*`), and component (`--button-primary-bg`) tokens. Use `oklch(L C H)` for uniform perceived lightness across hues and wide Display P3 gamut support. In dark mode:
- Avoid pure black `#000000` on large surfaces; anchor dark canvases at OKLCH Lightness `0.16` to `0.20` (`#121212`).
- Desaturate primary accents by `25%` to `35%` chroma and increase Lightness to prevent chromostereopsis.
- Use stepped semantic elevation tokens (`surface-container-lowest` through `highest`, e.g., OKLCH `L` `0.18` -> `0.22` -> `0.26` -> `0.30`) rather than stacked `rgba(255, 255, 255, ...)` overlays.

### Forced-colors mode and dynamic frame contrast

Every interactive control must preserve boundaries under `@media (forced-colors: active)` via `border: 1px solid transparent;` and `outline: 2px solid Highlight; outline-offset: 2px;` on `:focus-visible`.

When text sits over video, canvas animation, or moving gradients, sample background luminance across `0%`, `25%`, `50%`, `75%`, and `100%` animation milestones and add a localized scrim directly under the text bounding box whenever worst-case frames fall below WCAG AA (`AA-32`).

## 4. Responsive inspection and custom touch gestures

Build mobile-first with `min-width` content-driven breakpoints (commonly `640`, `768`, `1024px`) plus `clamp()`, avoiding desktop-first overrides or hiding core actions on narrow screens:
- **Pointer capability queries.** Adapt spacing with `@media (pointer: fine)` vs `@media (pointer: coarse)` and isolate hover states behind `@media (hover: hover) and (pointer: fine)` so touch devices never suffer sticky hover states (`AA-5`).
- **Safe areas.** Add `viewport-fit=cover` and `max(1rem, env(safe-area-inset-*))` padding on edge-pinned bars and footers.
- **Navigation and data adaptation.** Collapse multi-link headers cleanly to accessible drawers or bottom bars on narrow widths, convert dense tables to structured cards or `<details>/<summary>` blocks when horizontal scrolling harms readability, and serve art-directed `<picture>` or `srcset` width descriptors (`400w`, `800w`, `1200w`) with `sizes`.
- **Custom control gesture protocol.** For bespoke sliders, drag surfaces, or horizontally scrollable strips, a passing responsive layout screenshot proves geometry only, never gesture execution. Test each control in scope during verification:
  1. **Primary gesture.** Tap and drag with the target input mechanism; confirm the drag completes cleanly rather than stalling mid-track.
  2. **Scroll conflict isolation.** Swipe along the page scroll axis across the control (page scrolls cleanly without unintended value jumps) and drag along the control axis (moves the control without dragging the page).
  3. **Honest evidence labeling.** State explicitly in `$UXR_RUN_DIR/report.md` what produced the observation (`emulated viewport`, `synthesized touch`, rendering engine such as WebKit vs Chromium, or `physical device`) and move any unreachable hardware/touch gap to `uninspected`.

### Rendered dark hairline delta and quantitative fidelity

Hex math alone misses two recurring failure modes in dense workspaces and analytical mockups:

- **Antialiased dark hairlines (`AA-35`).** A `1px` dark-theme divider loses roughly `60%` of its theoretical contrast to antialiasing and reads as borderless on rendered output. Measure actual rendered gray-level delta against the adjacent background (`>= 40` gray levels target) and test every muted text token against secondary tinted chrome surfaces (muted cards, side rails, headers), not only primary `#FFFFFF`.
- **Quantitative and chart truthfulness (`AA-34`).** Before approving any ERP, finance, or analytics view, audit every visible number and chart together. Confirm line items sum to totals and percentages match the stated base, anchor bar/line charts at a zero baseline (or label truncation explicitly), verify X-axis dates match the active period filter, confirm sparkline peak/endpoint direction matches summary captions with labeled Y bounds, and reconcile navigation badges/KPI counts against visible rows or explicit pagination cues.
