# Anti-patterns and named visual tells

Every entry below flags an observable AI UI signature. Keep this catalog strictly separated from blocking accessibility failures (`ui-ux-review`) unless a WCAG or functional rule (`C-2`, `C-5`) is breached.

## Critical (ships as slop)

### The indented whitespace-pre bubble
Placing newlines and indentation spaces inside JavaScript template literals rendered in `whitespace-pre-wrap` or `whitespace-pre-line` causes the browser to display literal indentation gaps around short strings. Write `>${escapedText}<` flush against tag boundaries or call `.trim()`.

### Styling class as DOM state guard
Querying utility classes (`.text-muted-foreground`, `.text-gray-400`) to detect empty-state placeholders causes destructive data wiping when populated timestamps share the same utility color. Query explicit IDs or attributes (`#chat-empty-placeholder`, `[data-state="empty"]`).

### Unconstrained desktop chat canvas
Spanning chat bubbles edge-to-edge across wide monitors forces `800px+` eye jumps. Constrain conversational streams and input docks inside `max-w-3xl mx-auto w-full`.

### The purple-gradient hero and gradient headline text
Purple-to-blue/pink hero washes and `background-clip: text` gradient headlines scream generic AI output. Anchor to one surface hue, tinted neutrals, and solid ink headlines carrying contrast via scale and weight.

### Inter-everywhere on marketing pages
Defaulting unconfigured `Inter`, `Roboto`, `Open Sans`, or `Poppins` across both display and body removes typographic voice. Pair a distinct display face with a crisp body face per the Tokens & Color manual (adopting `Inter` only when an existing app codebase already standardizes on it).

### The 3-column feature grid and card-in-card nesting
Three uniform icon-above-heading cards in an equal grid or nested bordered cards flattens composition. Break column widths, mix spans, pull icons inline, or drop card chrome in favor of typographic spacing rhythm.

### The side-stripe card
Thick colored left borders (`4-6px`) across callouts and cards read as dated 2018 templates. Use uniform hairlines, subtle background shifts, or small square headings marks instead.

### Full-viewport centered hero and pure black/white flat fills
Centering every hero item inside `min-h-screen` or using raw `#000000`/`#ffffff` canvases (outside `modern-minimal` paper) flattens contrast. Anchor layout asymmetry, let hero height fit content cleanly at `1280x800`, and tint neutrals toward the anchor hue.

### Default-attractor sameness and Specimen fall-through
Repeating one macrostructure (`/* macrostructure: ... */`) across unrelated project pages, or defaulting unprompted builds to the `Specimen` look (left-margin numbers + oversized serif), erodes specificity. Rotate across the 21 macrostructures in `assets/macrostructures/` (inverting to consistency when `DESIGN.md` locks an app system).

### The AI nav and AI footer
Wordmark-left + 4-5 links + right CTA button + 1px white sticky bar (`N1a`), or 4-column (`Product / Company / Resources / Legal`) link footers (`Ft3`) on non-docs pages, copy default training templates. Route nav (`N1b` to `N13`) and footer (`Ft1` to `Ft8` except unprompted `Ft3`) per the Component Mechanics manual.

### Aurora-blob backgrounds and floating 3D orbs
Animated purple/pink/cyan mesh blobs or drifting blur spheres add meaningless visual noise. Replace with solid tinted surfaces, subtle noise texture, or interactive Tier A/B artwork per the Creative Motion & WebGL manual.

### Sound-on autoplay and lazy-loaded LCP
Missing `muted` on autoplay videos fails browser policies and interrupts readers (`<video autoplay muted loop playsinline>`), while `loading="lazy"` on hero LCP images ruins page load latency (`fetchpriority="high"` + preload on LCP only).

## Major (looks AI-generated)

- **Bounce/elastic UI easings.** Avoid `cubic-bezier(0.34, 1.56, 0.64, 1)` on buttons, modals, or tooltips; delegate UI springs to `ui-motion` and keep CSS transitions exponential ease-out (`cubic-bezier(0.16, 1, 0.3, 1)`).
- **Centered everything and italic display headlines.** Break uniform centering via asymmetric margins, and keep headings strictly upright roman (`font-style: normal`; reserve italics strictly for inline prose). Never flip one word inside a heading to italic.
- **Eyebrow labels on every section and horizontal tag-left/header-right rows.** Omit eyebrows unless genuine ordinal steps require them (`<= 1-2` max), and always stack eyebrows vertically above headings rather than side-by-side (`54` gate overrides structural parity requests).
- **Dark-mode shadow glow halos and glassmorphism bloat.** Elevate dark panels using lighter surface tokens rather than colored drop-shadow halos; cap glass blur to 1-2 functional overlays.
- **Hover-only reveals and missing `tabular-nums`.** Expose hover menus/tooltips to keyboard focus and coarse-pointer taps; enforce `font-variant-numeric: tabular-nums` on every price, date, metric, and counter column.
- **Universal scroll fade-ups and mismatched icon sets.** Keep one authored entrance moment per view (`impeccable-delta` #5) and use a single SVG icon library (`Lucide`, `Phosphor`, `Heroicons`, `Radix`, or `Solar`) with zero emoji icons (`✨`, `🚀`, `🎯`) in UI cards.
- **AI-illustration blobs and low-poly clay dioramas.** Reject corporate noodle characters and pastel clay dioramas; use real screenshots, Tier A/B geometric SVG art, or restrained post-processed assets.
- **Invented metrics (`AS-03` / `C-5`).** Never fabricate percentages, logos, or testimonials; use honest `—` / `[LOGO]` / `[REAL DATA]` slots or rebuild without proof bars.
- **Re-drawn UI chrome.** Never hand-code fake macOS traffic dots, URL bars, or smartphone frames around content; embed clean `<figure>` captures or bare typographic frames.
- **Mid-render token improvisation.** Never inject raw `#hex`, `oklch(...)`, or ad-hoc `font-family` outside declared root tokens.
- **Two-line clickable text.** Never let buttons, nav links, tabs, or CTAs wrap across lines (`white-space: nowrap`, shorter labels, or drawer collapse).
- **Lottie shortcuts and still WebGL heroes.** Replace boilerplate Lottie spinners/checkmarks with lightweight CSS/SVG, and keep Three.js strictly for interactive manipulable experiences (see the Creative Motion & WebGL manual).
- **01/06 section counters and bounce scroll cues.** Delete decorative section numbering and scrolling mouse icons; let content peeking across the fold invite scroll naturally.
- **Multi-dimensional convergence.** Diverge from prior un-locked views on `>= 4` of 6 dimensions (macrostructure, nav, hero device, rhythm, closing footer, signature move).

## Microinteraction tells

- Reject `transition-all`, uniform `hover:scale-105`, multi-property hover overload, animating hover gradients, and cursor-follower trails.
- Keep focus rings instant (never fade `outline`), delay hover tooltips `800-1000ms` vs `0ms` on keyboard focus, stack fixed corner toasts without shifting layout, delay spinners `>= 150ms` (or minimum `300ms` display), pause auto-carousels on hover/focus (WCAG 2.2.2), skip redundant "Done!" toasts on visible saves, and pair destructive undo toasts (`5-10s`) instead of habitable dialogs.

## Minor and precision layout defects

- **Typographic craft & naming.** Replace straight quotes, `--`, and `...` in rendered copy with proper curly quotes, `—` (`U+2014`), and `…` (`U+2026`); use realistic audience names instead of "Jane Doe", "Acme", or "Nexus"; use the 6-level named z-index scale instead of `z-index: 9999`; vary section vertical padding; avoid `width: 100vw` (scrollbar clipping).

<!-- rule-id: FED-AP-TRIGGER-CLEARANCE -->
### Displaced indicator icon and detached overlay action in flex triggers
Applying action-button clearance padding (`pe-*`, `pr-*`) to a flex-row trigger root pushes the trailing flex indicator inward into an overlaid action button; placing `w-full` on an outer wrapper while applying consumer `className` to the inner trigger detaches `end-*` overlays when custom widths are set.

**Fix.** Keep trigger inline padding uniform (`px-3`), pass width and layout classes to the shared wrapper or use an in-flow flex shell, and place logical clearance padding (`pe-*`) exclusively on the inner `<span>` wrapping `{children}`. Use logical properties (`pe-*`, `end-*`) so RTL layouts mirror cleanly.

## Audit reporting format

Emit findings compactly with CSS macrostructure stamp verification:
```text
[critical | major | minor] Tell name (file.ext:line)
  Why it fails (one line) -> Fix (one line)
Summary: N critical, M major, K minor
Verdict: ships as slop | reads as AI-generated | close, fix minors
```
