# Design tokens, color architecture, typography, and `DESIGN.md`

Define OKLCH palettes, cascade-safe exports, the 2-family and 3-size body typography discipline, custom theme construction, and portable `DESIGN.md` specifications. Static theme definitions live in `assets/themes/`.

## 1. OKLCH color system, spectrum, and contrast

Author palettes in perceptually uniform `oklch(L C H)` rather than distorting lightness across hues in HSL or RGB, and draw color from the subject's real materials, environment, and audience:
- **Explore beyond default tropes.** Reject automatic warm beige/cream with rust/terracotta (even when briefs mention artisanal, craft, food, warm, or vintage) and dark slate with neon purple glow unless explicitly requested. Explore a wider spectrum (bold chromatic color-blocking, deep roast/forest/ink/marine darks, cool architectural stone or silver, sunlit pastels, or crisp gallery light).
- **Four-layer palette.** *Paper* (`oklch(96-98% 0.005-0.015 H)` light; `oklch(12-16% 0.008-0.015 H)` dark), *Ink* (`oklch(16-22% 0.005-0.015 H)` light; `oklch(92-96% 0.005-0.01 H)` dark), subtle secondary surface and 5 to 9 *Neutral* steps tinted `0.005-0.018` chroma toward anchor hue, and one deliberate *Accent* (`0.12-0.22` chroma, keeping saturation `< 80%` and viewport fill `<= 3-5%` unless chromatic color-blocking or atmospheric radial wash is declared). Reserve extra status colors strictly for genuine interactive or semantic state.
- **Dark mode and state tinting.** Compensate light-on-dark halation by keeping dark canvases at OKLCH lightness `12%` to `18%` (never `#000000`), reducing accent chroma `0.02-0.04` while raising lightness `5-10%`, stepping elevated panels lighter by `+3%` per tier, and mixing hover/selected tints via `color-mix(in oklch, var(--color-accent) 10%, var(--color-paper))` rather than stacked white opacity overlays. On colored fills, derive secondary text from the surface hue or foreground rather than washed-out gray.
- **Verification.** Primary text, muted text, and placeholders require `>= 4.5:1` WCAG AA / `>= Lc 60` APCA; large headings (`>= 24px` or `>= 18.67px` bold), UI boundaries, icons, and `:focus-visible` outlines require `>= 3:1` / `>= Lc 45`; `--color-accent-ink` over `--color-accent` targets `>= 7:1` / `>= Lc 75`. Always pair status color with label, icon, or pattern.

## 2. Typography stacks, 2-family cap, and 3-size body discipline

Choose typefaces that match the subject's character rather than defaulting every creative or consumer brief to a display serif paired with a generic sans; geometric, neo-grotesk, or expressive sans display faces often provide stronger primary identity (`Operate`/`Read` may standardize on one versatile sans family across weights; adopt incumbent `Inter` when an existing codebase standardizes on it, never on greenfield marketing):
- **Strict 2-family ceiling.** Use at most **2 font families** across the project (either 1 versatile sans family across weights or a purposeful 2-font pairing loaded cleanly via `<link rel="preconnect">`, `@font-face`, or `next/font`). Do not add a 3rd monospace font for prices, timers, or counts; apply `font-variant-numeric: tabular-nums` on the body font unless building a code, documentation, or terminal tool.
- **Free Google Fonts and Fontshare allowlist (confirm license before paid foundry type).**
  - *Display*: `Geist`, `Bricolage Grotesque`, `Cabinet Grotesk`, `Clash Display`, `Satoshi`, `Anton`, `Big Shoulders Display`, `Tomorrow`, `Fraunces`, `Newsreader`, `Instrument Serif`, `Cormorant Garamond`, `Source Serif 4`, `DM Serif Display`, `Bodoni Moda`, `Sentient`, `Erode`, `Tanker`, `Inter Tight` (restrained UI only).
  - *Body*: `Geist`, `IBM Plex Sans`, `Switzer`, `General Sans`, `Newsreader`, `Source Serif 4`, `EB Garamond`, `Spectral`, `Crimson Pro`.
  - *Code/Terminal Mono (only for code, docs, or terminal tools)*: `Geist Mono`, `JetBrains Mono`, `IBM Plex Mono`, `Commit Mono`, `Space Mono`.
- **Banned unconfigured defaults.** Reject `Inter`, `Roboto`, `Open Sans`, `Lato`, `Poppins`, `Source Sans`, `DM Sans`, and `system-ui` on un-locked Persuade display surfaces; keep headings strictly upright roman without `<br><em>` italic splits; reserve italics strictly for running prose emphasis.
- **Strict 3-size body discipline and above-the-fold exemption.** Lock at most **3 font sizes across the body of the page** (`--text-heading`, `--text-body`, `--text-sm`, or 3 consistent utility scale steps), differentiating subheadings (`<h3>`), buttons, and labels via weight, font family, and text color rather than inventing intermediate `20px-24px` steps. Allow a 4th compact step only when the user explicitly requests a dense dashboard or multi-column data table. Above-the-fold hero display type (primary `<h1>`) and the navbar brand wordmark do not count against this 3-size limit (`clamp(3.5rem, 7.5vw, 8rem)` with `0.9-1.0` line-height when word count allows, tightening display tracking to `-0.02em` to `-0.05em`), while never placing tiny `< 13px` (`0.8125rem`) text above the fold.
- **Consistent body prose, lists, and case.** Render all body paragraphs and body bullet/numbered lists at one uniform body scale; never split consecutive paragraphs into an oversized `.lead` paragraph above smaller paragraphs, and never shrink body bullet lists down to caption size. Use **sentence case** for UI labels and table headers (avoid tracked-out `ALL CAPS` micro-labels), enforce `1.5-1.65` unitless body line-height, `<= 65ch` prose measure (`max-inline-size: 65ch`), `text-wrap: balance` (headings) / `pretty` (body), `font-display: swap`, `@font-face` metric overrides (`ascent-override`, `size-adjust`), and `font-variant-numeric: tabular-nums` on all numeric data. Contrast Persuade display vs body weight by `>= 300` units, and step dark-mode body down `50` units (`400->350`) or slightly open leading/tracking as needed.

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
