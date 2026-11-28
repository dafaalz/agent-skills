# Component mechanics, 50 archetypes, and curated libraries

Implement accessible pointer geometry, native top-layer dialogs, highlight contracts, single-component 8-state isolation, nav/footer routing (`assets/components/`), and single-purpose UI packages.

## 1. Core mechanics, target geometry, and focus contracts

1. **Tactile press feedback (`UIM-INV-11`).** Apply subtle press displacement (`active:scale-[0.98]` or `-translate-y-[1px]`) on push buttons and interactive chips. Never scale form control shells that anchor overlays (`select`, `combobox`, `datepicker` triggers).
2. **Skeletons, validation, concentric radii, and network safety.** Match skeleton geometry directly to final blocks (never swap full pages for circular spinners); validate forms on `onBlur` then live `onInput`; enforce `R_inner = max(0px, calc(outer - padding - border))`; guard async calls with `AbortController` and backoff (see the States & Resilience manual).
3. **Top-layer modals & relational focus.** Use native `<dialog>` or `popover` with `@starting-style` and `transition-behavior: allow-discrete` for zero-library entry/exit motion; use `:has(a:focus-visible)` / `:has(button:focus-visible)` on cards rather than JS focus listeners; expand card links with `after:absolute after:inset-0` while elevating secondary card controls with `relative z-10`.
4. **Target size and forced-colors focus rings.** Maintain `>= 24x24px` (`size-6`) fine-pointer hit areas (WCAG 2.2 SC 2.5.8) and expand to `>= 48x48px` (`@media (pointer: coarse)` with `>= 8px` gap, `>= 24px` center-to-edge passive-icon clearance such as `end-11`, and `>= 48px` center-to-center spacing such as `gap-6` on `size-6` actions). Never drop keyboard outlines; pair rings with forced-colors-safe `2px solid` outlines (`focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-transparent focus-visible:ring-2`).
<!-- rule-id: FED-CM-TARGET-HIGHLIGHT -->
5. **Selectable item highlight mechanics (`UX-A11Y-SELECT-HIGHLIGHT-TARGET`).** Place `group/item` with paired `focus:bg-accent data-[highlighted]:bg-accent` on the item root, and `group-focus/item:text-accent-foreground group-data-[highlighted]/item:text-accent-foreground` on secondary descriptions and leading icons.
6. **Hardware motion delegation.** Keep component CSS transitions on `transform` and `opacity` with reduced-motion fallbacks; delegate React springs, `motionStore`, and physics choreography to `ui-motion` (never store animating cursor coordinates in React `useState`; use `useMotionValue` in `'use client'` leaf components).

## 2. Single-component scope and global CSS contract

Route single-element requests (`< 30` words naming one control or component file) through **Component Scope**: inherit surrounding tokens/genre (`tokens.css` / `DESIGN.md`), omit page macrostructures/hero patterns, wire all **8 interaction states** (`default`, `hover`, `focus-visible`, `active`, `disabled`, `loading`, `error`, `success`), and emit a standalone `<ComponentName>.preview.tsx` / `.html` alongside the component file stamped with `/* component: <type>, genre: <genre>, theme: <theme>, states: all-8 */`.

Respect existing host stylesheets (`app/globals.css`, `src/index.css`) as **append-only**: keep `@import "tailwindcss"` intact, keep any `@import "tokens.css"` at line 1, map onto existing host variables rather than shadowing them, and reuse semantic names (`--color-ink`, never `--color-black`).

## 3. Component cookbook index and nav/footer routing (`assets/components/`)

Load only the specific archetype files required (`1` hero + `1` head + `1-2` feature + `1` CTA + `1` footer + `1` nav) from `assets/components/`. Vary both archetypes and within-archetype knobs across consecutive views (`nav` & `footer` never share across sequential un-locked builds):
- **Heroes (`h1`-`h9`).** `H1 Marquee`, `H2 Split diptych` (`7/5` / `6/6` / `5/7`), `H3 Quote led`, `H4 Stat led`, `H5 Letter`, `H6 Photographic`, `H7 Clipped demo video`, `H8 Mockup split`, `H9 Custom illustration`.
- **Section heads (`s1`-`s5`).** `S1 Left-margin` (opt-in editorial only; stack eyebrow above heading per `54`), `S2 Hanging`, `S3 Sticky pinned` (`top: var(--banner-height)`), `S4 Inline`, `S5 Bottom-anchored`.
- **Features, CTAs, Proof.** Features (`f1-bento-grid`, `f2-sticky-scroll-stack`, `f3-tabular-spec-sheet`, `f4-step-sequence`, `f5-annotated-screenshot`, `f6-product-card-grid`); CTAs (`c1-outlined-chip`, `c2-inline-form-as-cta`, `c3-typographic-link`, `c4-sticky-bottom-bar`); Proof (`t1-pull-quote-with-marginalia`, `t2-logo-wall-hairline`, `t3-single-huge-quote`, `t4-numbered-stat-strip`).
- **Nav (`n1`-`n13`) & Footer (`ft1`-`ft8`) routing.** Never default blindly to `N1a` (use only for 2-link pages; prefer `N1b` SaaS three-section, `N5` floating pill, `N6` masthead, `N7` brutal slab, `N8` terminal, `N9` edge-aligned, `N10` scroll-morph, `N11` mega-menu, `N12` retract banner, `N13` cmd-K pill, `N3` side rail, `N4` hidden `Cmd+K`). Default away from `Ft3` 4-column link footers unless building a real docs hub; pick `Ft1` masthead, `Ft2` inline single-line, `Ft4` dense colophon, `Ft5` statement, `Ft6` letter close, `Ft7` newsletter-first, or `Ft8` marquee.
- **Mobile collapse (`60rem` layout / `40rem` type).** Below `60rem`, drop tilts, unstick scrolled panes, stack `H7`/`H8`/`F2` to `1fr`, drop `F1` Bento to `2-col -> 1-col`. Below `40rem`, collapse multi-link navs (`N1b`/`N5`-`N8`) cleanly into sheet drawers, convert tables/specs to stacked rows, ensure `>= 48x48px` coarse touch targets (`>= 8px` gap), keep `loading="lazy"` strictly below the fold, and drop scroll-linked viewport motion.

## 4. Curated single-purpose UI packages

Inspect `package.json` first; keep equivalent incumbent packages (`react-window` for `Virtuoso`, etc.) unless asked to swap, recommend one match per category, and state explicitly when requirements fall outside this table:

| Capability | Primary package | Notes |
| --- | --- | --- |
| Accessible primitives (dialog, menu, select, popover) | `base-ui` | Replaces clickable `div` overlays |
| Command palette / OTP / Toasts | `cmdk`, `input-otp`, `Sonner` | Replaces ad-hoc toast/OTP state |
| Motion, number tick, text morph | `motion`, `NumberFlow`, `torph` | Delegate physics config to `ui-motion` |
| Charts (streaming vs analytics) | `Liveline`, `recharts` | Dynamic `import()` for heavy bundles |
| DnD, virtualization (>1,000 rows), debug controls | `dnd kit`, `Virtuoso`, `Leva` / `dialkit` | Virtualize long lists automatically |
| Client state, class helpers, theme toggle | `zustand`, `clsx` + `cva`, `next-themes` | Avoid multi-tier ternary strings |
| Syntax highlighting, dynamic OG, 3D globe | `shiki`, `Satori`, `Cobe` | Lazy-load heavy 3D globes |
