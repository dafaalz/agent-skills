Run systematic technical quality checks and generate a prioritized audit report. Document defects with verifiable evidence rather than applying unapproved fixes.

This is a code-level audit, not a visual taste critique. Check what is measurable and verifiable in the rendered DOM and source implementation.

**Web only.** Native platforms (`ios`, `android`, `adaptive`) route to the native platform audit checklist instead; switch context if auditing a native target.

## Diagnostic scan

Run deterministic and static checks across 5 dimensions. Score each dimension 0 to 4 using the rubric below.

### 1. Accessibility (A11y)

Check for the following defects:
- **Contrast issues.** Text contrast ratios below 4.5:1 for normal text (3:1 large text, 7:1 AAA target).
- **Motion sensitivity.** Under `prefers-reduced-motion: reduce`, preserve state change and hierarchy without `useReducedMotion()` JSX tree branching; collapse spatial springs into 120 to 150ms opacity/border/tint dissolves (`ui-motion` `INV-02` and `INV-06`), flag destructive global `0.01ms` resets that erase useful state feedback, and flag motion that blocks focus, reading, or task completion.
- **Missing ARIA.** Interactive elements without proper roles, accessible names, or state attributes.
- **Keyboard navigation.** Missing visible `:focus-visible` outlines, illogical tab order, or keyboard traps.
- **Semantic HTML.** Improper heading hierarchy, missing landmarks, or clickable `<div>` elements instead of `<button>` / `<a>`.
- **Alt text.** Missing or non-descriptive image descriptions.
- **Form issues.** Inputs without persistent `<label>` elements, unlinked errors (`aria-describedby`), or missing required indicators.

Score 0 to 4 rubric: 0 Inaccessible (fails WCAG A), 1 Major gaps (few ARIA labels, broken keyboard nav), 2 Partial (some accessibility effort, significant gaps), 3 Good (WCAG AA mostly met, minor gaps), 4 Excellent (WCAG AA fully met, approaches AAA).

### 2. Performance

Check for the following defects:
- **Layout thrashing.** Reading and writing layout properties inside synchronous loops.
- **Expensive animations.** Casual layout-property transitions, unbounded blur/filter/shadow effects, or animations dropping frames.
- **Non-compositor spring properties.** Springs animating `width`, `height`, `top`, `left`, `margin`, or `padding` (`blocking`; restrict springs to `transform` and `opacity` with `compositorTarget` assertions).
- **Spring duration zero trap.** Passing `{ duration: 0 }` or `{ type: "spring", duration: 0 }` without explicit `type: "tween"` to disable motion, which causes Framer Motion to run default spring physics.
- **Spring concurrency starvation.** Exceeding 6 concurrent springs on constrained devices or 12 on desktop without `motionStore` slot acquisition, storing animating values in React `useState` instead of `useMotionValue`/`useTransform`, or omitting root `<MotionConfig reducedMotion="user">`.
- **Subgrid layout animation collisions.** Applying `container-type` directly on an element declaring `grid-template-columns: subgrid`, or applying `contain: layout` on cell wrappers without portaling fixed descendants (popovers/tooltips) to `document.body`.
- **Filter and layer promotion bottlenecks.** Placing `backdrop-filter` or `filter: blur()` inside spring-animated elements or on any ancestor wrapping a spring subtree, or exceeding 6 active runtime `will-change: transform` elements (`data-will-change-count > 6`).
- **Micro-distance travel overreach.** Inline micro-interactions translating > 6px (standard 4px), modals translating > 12px (standard 8px), or page transitions translating > 30px.
- **Zero-CLS skeleton footprint.** Asynchronous skeletons with mismatched geometry, unitless line-height tokens (must declare `px`, `rem`, `em`, or `ch`), or missing fixed card `block-size` bindings (`CLS < 0.01`).
- **Missing optimization and bundle weight.** Unoptimized assets lacking lazy loading, broad `will-change` at rest, unnecessary imports, or avoidable React re-renders.

Score 0 to 4 rubric: 0 Severe issues (layout thrash, unoptimized render path), 1 Major problems (missing lazy loading, expensive animations), 2 Partial (some optimization, gaps remain), 3 Good (mostly optimized), 4 Excellent (fast, lean, zero CLS).

### 3. Theming

Check for the following defects:
- **Hard-coded colors.** Literal hex or RGB colors outside semantic design tokens.
- **Broken dark mode.** Missing dark variants or low contrast in dark theme.
- **Inconsistent tokens.** Misapplied token tiers or mixed scales.
- **Un-namespaced bare semantic tokens.** Declaring bare keys like `--color-bg` in Tailwind v4 `@theme` blocks causing compile-time collision; require `--agentfx-sem-*` and `[data-ds-preset]`.
- **Missing cascade layers on preset tokens.** Omitting `@layer ds-base, ds-preset, ds-utilities;`, allowing bundler CSS order to override presets with base defaults.
- **Destructive token wiping.** Using `--color-*: initial` inside preset themes, wiping the shared token namespace.
- **Theme switching failures.** Static values that stay stale when switching presets or light/dark modes.

Score 0 to 4 rubric: 0 No theming (hard-coded everywhere), 1 Minimal tokens, 2 Partial (inconsistent token usage), 3 Good (minor hard-coded leftovers), 4 Excellent (full layered token system).

### 4. Responsive design

Check for the following defects:
- **Fixed widths.** Hard-coded widths that break narrow viewports down to 320px.
- **Touch targets.** Fine-pointer interactive elements below `24x24px` (`size-6`, WCAG 2.2 SC 2.5.8), coarse-pointer targets below `48x48px` (`@media (pointer: coarse)` with `< 8px` gap or `< 24px` center-to-edge clearance), or compact icon buttons (`< 32px`) lacking pseudo-element hit expansion (`after:absolute after:-inset-2`).
- **Touch pseudo-hover traps.** Hover animations lacking event-driven suppression or `@media (hover: hover) and (pointer: fine)` isolation, leaving sticky hover states after taps.
- **Broken touch interaction.** Custom sliders, drag surfaces, or control strips whose primary gesture fails under touch, swallows page scroll, or locks up after an interrupted gesture (mouse-only handlers, missing `touch-action`, or un-cleared state on cancel, lost capture, or blur). Synthesize touch when browser tooling supports it and state the exact evidence type (`emulated viewport`, `synthesized touch`, `engine`, `physical device`) and untested gaps.
- **Horizontal scroll and text scaling.** Content overflow on mobile or overlapping text under 200% zoom and browser font scaling.

Score 0 to 4 rubric: 0 Desktop-only (breaks on mobile), 1 Major issues, 2 Partial, 3 Good (minor target or overflow gaps), 4 Excellent (fluid, compliant pointer bounds, verified touch gestures).

### 5. Implementation integrity

Verify deterministic DOM findings in context alongside visual inspection. Check for repeated shortcuts, design-system drift, misleading placeholder metrics, and generic interchangeable structure. Keep deterministic findings separate from qualitative craft observations (`advisory` channel) and flag false positives.

For desktop webviews (Electron, NW.js, CEF, WebView2), launch with a loopback DevTools port on `127.0.0.1:9222` (`--remote-debugging-port=9222`), keep the window visible on screen so pixel contrast reads remain accurate, inspect via CDP/Playwright and `scripts/scroll-walk-probe.js`, and restore window state afterward. Note that Tauri on macOS (WKWebView) and Linux (WebKitGTK) do not expose CDP; inspect source code directly and record the rendered DOM check under `uninspected`.

Score 0 to 4 rubric: 0 Systemic drift, 1 Major repeated failures, 2 Several verified issues, 3 Minor isolated issues, 4 Coherent and intentional.

## Report assembly and routing

Summarize dimension scores out of 20 (18 to 20 Excellent, 14 to 17 Good, 10 to 13 Acceptable, 6 to 9 Poor, 0 to 5 Critical) and classify every defect by severity and channel (`P0` Blocking, `P1` Major WCAG/contract violation -> `blocking`; `P2` Minor, `P3` Polish -> `advisory` unless blocking rule triggered). Route fixes strictly to existing repo skills:

- **Visual restyling, tokens, layout, responsive fixes, hardening, onboarding.** Route to `frontend-design` with `$UXR_RUN_DIR/report.md`.
- **Spring physics, choreography, reduced-motion transitions.** Route to `ui-motion`.
- **Re-verification or microcopy refinement.** Route to `ui-ux-review` after edits land.

Keep `P3` items restrained so critical accessibility and runtime bottlenecks stand out clearly. Omit speculative recommendations not tied to verified DOM or code evidence.
