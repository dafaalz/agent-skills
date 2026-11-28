# Design tokens, color architecture, typography, and `DESIGN.md`

Define OKLCH palettes, cascade-safe exports, the 2+1 typography rule, custom theme construction, and portable `DESIGN.md` specifications. Static theme definitions live in `assets/themes/`.

## 1. OKLCH color system and contrast

Author palettes exclusively in perceptually uniform `oklch(L C H)` rather than distorting lightness across hues in HSL or RGB:
- **Four-layer palette.** *Paper* (`oklch(96-98% 0.005-0.015 H)` light; `oklch(12-16% 0.008-0.015 H)` dark), *Ink* (`oklch(16-22% 0.005-0.015 H)` light; `oklch(92-96% 0.005-0.01 H)` dark), 5 to 9 *Neutral* steps tinted `0.005-0.018` chroma toward anchor hue, and one primary *Accent* (`0.12-0.22` chroma, keeping saturation `< 80%` and viewport fill `<= 3-5%` unless atmospheric radial wash is declared).
- **Dark mode & state tinting.** Compensate light-on-dark halation by keeping dark canvases at OKLCH lightness `12%` to `18%` (never `#000000`), reducing accent chroma `0.02-0.04` while raising lightness `5-10%`, stepping elevated panels lighter by `+3%` per tier, and mixing hover/selected tints via `color-mix(in oklch, var(--color-accent) 10%, var(--color-paper))` rather than stacked white opacity overlays. On colored fills, derive secondary text from the surface hue or foreground rather than washed-out gray.
- **Verification.** Body and placeholder text require `>= 4.5:1` WCAG / `>= Lc 60` APCA; large headings (`>= 24px` or `>= 18.67px` bold), UI boundaries, icons, and `:focus-visible` outlines require `>= 3:1` / `>= Lc 45`; `--color-accent-ink` over `--color-accent` targets `>= 7:1` / `>= Lc 75`. Always pair status color with label, icon, or pattern.

## 2. Typography stacks and the `2+1` rule

Choose fonts by surface mode (`Persuade`/`Experience` pair distinctive display with clean body; `Operate`/`Read` may standardize on one workhorse family with tight weight bounds `400-500` and fixed `rem` steps; adopt incumbent `Inter` when an existing repo standardizes on it, never on greenfield marketing):
- **The `2+1` ceiling.** Cap any page at `<= 3` families (`--font-display`, `--font-body`, optional `--font-outlier` for wordmark or single hero stat in at most `<= 2` slots; monospace counts toward the 3-family budget when used outside code blocks).
- **Free Google Fonts & Fontshare allowlist (confirm license before paid foundry type).**
  - *Display*: `Fraunces`, `Newsreader`, `Instrument Serif`, `Cormorant Garamond`, `Source Serif 4`, `DM Serif Display`, `Bodoni Moda`, `Geist`, `Bricolage Grotesque`, `Anton`, `Big Shoulders Display`, `Tomorrow`, `Cabinet Grotesk`, `Clash Display`, `Satoshi`, `Sentient`, `Erode`, `Tanker`, `Inter Tight` (restrained UI only).
  - *Body*: `Geist`, `IBM Plex Sans`, `Switzer`, `General Sans`, `Newsreader`, `Source Serif 4`, `EB Garamond`, `Spectral`, `Crimson Pro`.
  - *Mono/Outlier*: `Geist Mono`, `JetBrains Mono`, `IBM Plex Mono`, `Commit Mono`, `Space Mono`.
- **Banned unconfigured defaults.** Reject `Inter`, `Roboto`, `Open Sans`, `Lato`, `Poppins`, `Source Sans`, `DM Sans`, and `system-ui` on un-locked Persuade display surfaces; reject italic headings or italic words inside upright headings; reserve italics strictly for running prose emphasis.
- **Scale, length caps, and rendering.** Use a modular `1.25` scale from `16px` (`--text-display: clamp(2.75rem, 5vw + 1rem, 5.25rem)`, hard cap `<= 6rem`). Keep hero `h1 <= 7 words / 50 chars` when authoring copy (`21-50ch` full display, `51-90ch` step down to `--text-display-s`, `> 90ch` cap `--text-4xl`). Enforce `line-height >= 1.0` (`1.02-1.08`) on uppercase display heads to avoid cap-collision, `1.5-1.65` unitless body, `45-75ch` (`max-inline-size: 65ch`), `text-wrap: balance` (headings) / `pretty` (body), `font-display: swap`, `@font-face` metric overrides (`ascent-override`, `size-adjust`), and `font-variant-numeric: tabular-nums` on all numeric data. Contrast Persuade display vs body weight by `>= 300` units (`200/800` or `400/700`), and step dark-mode body down `50` units (`400->350`) or slightly open leading/tracking as needed.

## 3. Custom theme construction (`Tuned` and `Bespoke`)

Trigger a custom OKLCH palette only on explicit custom requests, named brand hex/OKLCH anchors, multi-attribute vibes outside `assets/themes/`, mood swatches, or singular bespoke page structures; otherwise use catalog rotation for un-locked pages. Construct custom tokens in order:
1. Convert or map anchor accent (chroma `0.12-0.20`).
2. Set tinted Paper `L` (`95-98%` bright, `92-95%` archival, `12-18%` dark; chroma `0.005-0.020`) plus `+2-4%` / `+5-7%` elevation steps.
3. Set Ink opposite Paper (`16-24%` light; `88-96%` dark) plus rules (`70-82%` light / `26-34%` dark), `--color-muted`, `--color-focus`, and contrast-checked `--color-accent-ink`.
4. Tag diversification axes (`paper-band / display-style / accent-hue`) in the top CSS stamp (`/* route: custom ... */`).

## 4. Portable `DESIGN.md` spec and canonical exports

Generate `DESIGN.md` via **Scan mode** (extract `--color-*`, `--font-*`, `--spacing-*`, Tailwind `@theme`, token JSON, and computed DOM styles -> confirm creative north star) or **Seed mode** (pre-code direction scaffold carrying only `name`/`description` frontmatter and `<!-- SEED: run frontend-design Scan mode once implementation code exists. -->`). Never silently overwrite an existing `DESIGN.md`.

Use optional YAML frontmatter (`colors`, `typography`, `rounded`, `spacing`, `components` capped at 8 props: `backgroundColor`, `textColor`, `typography`, `rounded`, `padding`, `size`, `height`, `width`; put shadows, motion, focus rings, and HTML/CSS snippets in companion `$FED_RUN_DIR/design-sidecar.json` if needed) followed by the **8 canonical sections in fixed order**:
1. `## Overview` (`Creative North Star` + `Key Characteristics`)
2. `## Colors` (Primary / Secondary / Tertiary / Neutral + `**The [Name] Rule.**`)
3. `## Typography` (stack + Hierarchy + Named Rules)
4. `## Layout`
5. `## Elevation & Depth`
6. `## Shapes`
7. `## Components` (Buttons, Chips, Cards, Inputs, Navigation, Signature)
8. `## Do's and Don'ts`

Keep frontmatter normative without contradicting prose. When exporting tokens, always emit `tokens.css` as source of truth (imported at line 1 via `@import "tokens.css";`, appended *after* `@import "tailwindcss"` in existing global CSS files, never replacing existing host stylesheets wholesale), alongside Tailwind v4 `@theme` (`--spacing-*` + `--agentfx-sem-*` layer rules in the Style Presets & Surfaces manual), W3C DTCG `tokens.json` (`$value`/`$type`), or shadcn/ui space-separated OKLCH triples (`<L%> <C> <H>`).
