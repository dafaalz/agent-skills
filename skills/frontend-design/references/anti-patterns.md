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

### The 3-column feature grid and nested card cages
Three uniform icon-above-heading cards in an equal grid or bordered cards nested inside cards flatten composition and add noisy boxes. Break column widths, mix spans, pull icons inline, or group content with whitespace, `1px` dividers, or surface tint instead of nested card cages.

### The side-stripe card
Thick colored left borders (`4-6px`) across callouts and cards read as dated 2018 templates. Use uniform hairlines, subtle background shifts, or plain typographic hierarchy instead.

### The generic `50/50` split hero, unprompted hero banner, and pure flat fills
Splitting a hero into a half-width left column (`H1 + long paragraph + button + underlined link + divider + 3-4 bottom stat columns`) beside a right-hand media box shrinks headline presence and repeats one template. Similarly, forcing a `100vh` marketing hero onto news, blogs, dashboards, docs, directory indexes, utility tools, or resumes buries real content. Open content/workspace formats directly into live content; when a hero is earned, command full width, center, or depth (monumental `<h1>` plus wide interactive stage, full-bleed takeover, layered depth occlusion, or poster choreography) with `<= 25` words, one primary action, zero bottom KPI strip, and domain-tinted surfaces instead of raw `#000000`/`#ffffff` outside `modern-minimal` paper.

### Default-attractor sameness and Specimen fall-through
Repeating one macrostructure (`/* macrostructure: ... */`) across unrelated project pages, or defaulting unprompted builds to the `Specimen` look (left-margin numbers + oversized serif), erodes specificity. Rotate across the 21 macrostructures in `assets/macrostructures/` (inverting to consistency when `DESIGN.md` locks an app system).

### The AI nav and AI footer
Wordmark-left + 4-5 links + right CTA button + 1px white sticky bar (`N1a`), or 4-column (`Product / Company / Resources / Legal`) link footers (`Ft3`) on non-docs pages, copy default training templates. Route nav (`N1b` to `N13`) and footer (`Ft1` to `Ft8` except unprompted `Ft3`) per the Component Mechanics manual.

### Aurora-blob backgrounds and floating 3D orbs
Animated purple/pink/cyan mesh blobs or drifting blur spheres add meaningless visual noise. Replace with solid tinted surfaces, subtle noise texture, or interactive Tier A/B artwork per the Creative Motion & WebGL manual.

### Sound-on autoplay and lazy-loaded LCP
Missing `muted` on autoplay videos fails browser policies and interrupts readers (`<video autoplay muted loop playsinline>`), while `loading="lazy"` on hero LCP images ruins page load latency (`fetchpriority="high"` + preload on LCP only).

## Major (looks AI-generated)

- **Bounce/elastic UI easings and idle bobbing loops.** Avoid `cubic-bezier(0.34, 1.56, 0.64, 1)` on buttons, modals, or tooltips and omit idle bobbing loops; delegate UI springs to `ui-motion` and keep CSS transitions brisk (`140ms-240ms`, smooth ease-out such as `cubic-bezier(0.22, 1, 0.36, 1)` or `cubic-bezier(0.16, 1, 0.3, 1)`, never `ease-in` on entrances).
- **Generic centered boilerplate and `<br><em>` italic headline splits.** Avoid stacking eyebrow + long paragraph + two buttons + bottom stats in a uniform centered column, keep headings strictly upright roman (`font-style: normal`, whole without `<br><em>` italic splits), and reserve italics strictly for inline prose.
- **Pre-heading eyebrows, decorative non-interactive chips/badges/tags, and hero spec strips.** Start sections directly with `<h1>` or `<h2>` (zero `.eyebrow`/`.kicker` labels, zero `ALL CAPS` kickers, zero `"Location · Batch · Status"` lines above headings). Omit decorative non-interactive badges, chips, or category tags of any shape (rounded capsule or square/bordered box) above headings, over images, or inside cards, and omit `3-4` column bottom hero stat strips; convey metadata with plain typographic hierarchy and reserve bordered or capsule shapes strictly for interactive controls or genuine semantic status cells inside data tables and API references.
- **Button walls and paired secondary hero links.** Cap marketing and content sections at one primary CTA button (do not automatically pair every primary button with a second underlined link or ghost button unless the workflow requires two distinct actions). Use non-button selection controls (connected segmented toggles, tabs, radios, switches, `<select>`, or direct canvas interaction) for modes, sizes, filters, or settings instead of clusters of separate bordered buttons.
- **Dark-mode shadow glow halos and glassmorphism bloat.** Raise dark panels using lighter surface tokens rather than colored drop-shadow halos; cap glass blur to 1-2 functional overlays.
- **Hover-only reveals, 3rd monospace fonts, and missing `tabular-nums`.** Expose hover menus/tooltips to keyboard focus and coarse-pointer taps; cap pages at 2 font families and apply `font-variant-numeric: tabular-nums` on the body font for prices, timers, dates, metrics, and counters instead of adding a 3rd monospace font (reserve monospace strictly for code, docs, or terminal tools).
- **Body size sprawl and tiny above-the-fold text.** Cap body typography at 3 distinct font sizes (4 only for explicitly requested dense dashboards/tables; hero `<h1>` and navbar wordmark exempt), keep all body paragraphs and bullet/numbered lists at one uniform scale (no oversized `.lead` split above smaller paragraphs or caption-shrunk lists), use sentence case for UI labels and table headers, and never place `< 13px` (`0.8125rem`) text above the fold.
- **Universal scroll fade-ups and mismatched icon sets.** Keep one authored entrance moment per view (check #5) and use a single SVG icon library (`Lucide`, `Phosphor`, `Heroicons`, `Radix`, or `Solar`) with zero emoji icons (`✨`, `🚀`, `🎯`) in UI cards.
- **AI-illustration blobs and low-poly clay dioramas.** Reject corporate noodle characters and pastel clay dioramas; use project-relative generated visuals (one unique visual per item), real screenshots, or bespoke inline SVG/CSS/Canvas art, never guessing external image URLs.
- **Invented metrics (`AS-03` / `C-5`) and spec-led headings.** Never fabricate percentages, logos, or testimonials; use honest `[LOGO]` / `[REAL DATA]` slots or rebuild without proof bars. Lead `<h1>` through `<h3>` with user benefits (`"Lightweight shell"`) rather than raw specs (`"2.6 kg Cabin Mass"`).
- **Re-drawn UI chrome.** Never hand-code fake macOS traffic dots, URL bars, or smartphone frames around content; embed clean `<figure>` captures or bare typographic frames.
- **Mid-render token improvisation.** Never inject raw `#hex`, `oklch(...)`, or ad-hoc `font-family` outside declared root tokens.
- **Two-line clickable text.** Never let buttons, nav links, tabs, or CTAs wrap across lines (`white-space: nowrap`, shorter labels, or drawer collapse).
- **Lottie shortcuts and still WebGL heroes.** Replace boilerplate Lottie spinners/checkmarks with lightweight CSS/SVG, and keep Three.js strictly for interactive manipulable experiences (see the Creative Motion & WebGL manual).
- **Decorative numbering and fake telemetry.** Delete `01`, `02`, `[ 01 / 04 ]`, and Roman numeral heading prefixes unless steps are a genuine sequence; omit synthetic `"LIVE"` dots, `"SCROLL"` cues, bounce scroll mice, and rotated edge text.
- **Multi-dimensional convergence.** Diverge from prior un-locked views on `>= 4` of 6 dimensions (macrostructure, nav, hero device, rhythm, closing footer, signature move).

## Microinteraction tells

- Reject `transition-all`, uniform `hover:scale-105`, multi-property hover overload, animating hover gradients, and cursor-follower trails.
- Keep focus rings instant (never fade `outline`), delay hover tooltips `800-1000ms` vs `0ms` on keyboard focus, stack fixed corner toasts without shifting layout, delay spinners `>= 150ms` (or minimum `300ms` display), pause auto-carousels on hover/focus (WCAG 2.2.2), skip redundant "Done!" toasts on visible saves, and pair destructive undo toasts (`5-10s`) instead of habitable dialogs.

## Minor and precision layout defects

- **Copy hygiene and naming.** Keep generated HTML and JS copy free of em-dashes or spaced en-dashes (use commas, periods, or parentheses while preserving user-supplied text verbatim), avoid philosophical manifestos, stacked adjectives, and fourth-wall design comments, use realistic audience names instead of "Jane Doe", "Acme", or "Nexus", use the 6-level named z-index scale instead of `z-index: 9999`, vary section vertical padding, and avoid `width: 100vw` (scrollbar clipping).

<!-- rule-id: FED-AP-TRIGGER-CLEARANCE -->
### Displaced indicator icon and detached overlay action in flex triggers
Applying action-button clearance padding (`pe-*`, `pr-*`) to a flex-row trigger root pushes the trailing flex indicator inward into an overlaid action button; placing `w-full` on an outer wrapper while applying consumer `className` to the inner trigger detaches `end-*` overlays when custom widths are set.

**Fix.** Keep trigger inline padding uniform (`px-3`), pass width and layout classes to the shared wrapper or use an in-flow flex shell, and place logical clearance padding (`pe-*`) exclusively on the inner `<span>` wrapping `{children}`. Use logical properties (`pe-*`, `end-*`) so RTL layouts mirror cleanly.

### Middle-dot meta strings and decorative button arrows

Joining unrelated metadata with middle dots (`A · B · C`) or placing trailing arrow glyphs (`↗`, `→`) inside routine primary and secondary buttons.

**Why it fails.** Dense delimiter chains slow horizontal scanning and read as generated template copy, while repeated button arrows compete visually with labels that already name the action.

**Fix.** Replace middle-dot strings with aligned columns, whitespace, or parenthetical dates, and omit trailing arrows from standard verb-object buttons (reserving direction glyphs strictly for navigation or external links).

### Uniform SemiBold weight inflation in Operate views

Setting page titles, KPI numerals, table rows, badges, and buttons all at `font-weight: 600` across dense workspace screens.

**Why it fails.** When every tier shouts at the same weight, primary focal points disappear and the interface reads cramped and synthetic rather than calm and scannable.

**Fix.** Default Operate headings and large KPI figures to weight `400`, body and interactive controls to `400` or `500`, and reserve `600` strictly for subtle disambiguation where size or color alone cannot separate levels.

### Unchecked programmatic render bounds and default fills

Accepting exit code `0` from headless design, SVG, PDF, or canvas generators without visually inspecting exported frames.

**Why it fails.** Headless renderers frequently assign opaque default fills when `fill` is omitted, wrap or clip text inside narrow fixed-width containers, and shift vector paths by their internal bounding-box minimum coordinates.

**Fix.** Set transparent fills explicitly (`"none"`), compute proportional text-width budgets before emission, normalize vector coordinates relative to their declared box origin, and inspect every exported frame image plus a fresh-context visual critique before claiming completion.

## Audit reporting format

Emit findings compactly with CSS macrostructure stamp verification:
```text
[critical | major | minor] Tell name (file.ext:line)
  Why it fails (one line) -> Fix (one line)
Summary: N critical, M major, K minor
Verdict: ships as slop | reads as AI-generated | close, fix minors
```
