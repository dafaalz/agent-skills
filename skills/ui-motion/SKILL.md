---
name: ui-motion
description: Use when designing, implementing, or auditing CSS transitions, @starting-style, WAAPI, FLIP morphs, View Transitions, scroll-driven animations, gesture physics, Core Web Vitals motion impact, landing choreography, or reduced-motion fallbacks. Don't use for static layout styling (use frontend-design), full WCAG audits (use ui-ux-review), prose editing (use unslop), or general architecture scoping (use brainstorming).
---

# UI motion engineering

Design, implement, and audit compositor-accelerated interface and editorial motion with deterministic timing, interruptible physics, and reduced-motion state preservation.

<HARD-GATE>
Write-Target Boundary. Declare `UIM_RUN_ID` (alphanumeric and dashes) before Step 1. Store all run artifacts under `.agents/state/ui-motion/${UIM_RUN_ID}/` via atomic temp-file rename (`gate.json`, `audit-findings.md`). In Author mode, write only to component stylesheets, motion tokens, animation hooks, and motion JSX attributes (`data-motion*`, `data-revealed`, `data-direction`, `style`, `ref`, pointer/transition handlers, `isNew`, `aria-label`, `aria-hidden`) in user-targeted files, plus `.agents/state/ui-motion/${UIM_RUN_ID}/gate.json`. In Audit mode, write only to `.agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` and `docs/plans/ui-motion-${UIM_RUN_ID}-plan.md`, never touching application source files. Before overwriting pre-existing `prefers-reduced-motion` blocks, write `"reduced_motion_confirm": "pending"` to `gate.json` and halt for user approval.
</HARD-GATE>

## Modes

Declare the active operating mode before executing Step 1:
- `author` (default). Execute Steps 1 through 6 sequentially (skipping Steps 2 through 4 when Step 1 marks `"eligible": false`) to produce motion styles, hooks, and attribute bindings.
- `audit`. Execute Steps 1 through 6 in non-mutating inspection mode, record findings in `.agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` and `docs/plans/ui-motion-${UIM_RUN_ID}-plan.md`, and halt without writing `gate.json` or mutating source files.

## Reference routing (strict 1-file load budget, max 180 lines per module)

| Motion domain | Reference module | Exclusive load trigger |
|---|---|---|
| High-frequency tactile | [references/high-frequency-and-tactile.md](references/high-frequency-and-tactile.md) | Buttons, `0ms` shortcuts, CSS `linear()` springs, `INV-11` form shells, pointer/haptics, tabular counters |
| Components and layout morphs | [references/components-and-orchestration.md](references/components-and-orchestration.md) | Dialogs, drawers, toasts, compositor accordions, `@starting-style`, View Transitions, FLIP, subgrid/portals |
| Landing and editorial | [references/landing-and-editorial.md](references/landing-and-editorial.md) | Hero LCP contract, sub-linear stagger, reveals, bounded magnetics, scroll timelines, spotlights, kinetic type |
| Physics, runtime, and platforms | [references/physics-and-runtime.md](references/physics-and-runtime.md) | Fixed-timestep Euler `rAF`, gesture velocity/rubber-band, React 19 SSR hydration, reduced-motion JS sync, CWV, shells |
| Audit playbook (Audit mode only) | [references/audit-and-plans.md](references/audit-and-plans.md) | Loaded strictly in `audit` mode; never loaded in `author` mode |

## Execution invariants

<!-- rule-id: UIM-INV-01 -->
- **INV-01 Zero-latency keyboard execution.** Keyboard shortcuts, command palettes, and focus navigation (`Cmd+K`, `Esc`, `Tab`, `Arrow`) execute in `0ms` with synchronous `.focus({ preventScroll: true })`.
<!-- rule-id: UIM-INV-02 -->
- **INV-02 Vestibular safety and state feedback.** Under `prefers-reduced-motion: reduce`, neutralize spatial travel and scroll-driven timelines (`animation-timeline: auto !important`), zero both duration and delay (`animation-duration: 0.01ms !important`, `animation-delay: 0ms !important`, `transition-delay: 0ms !important`), ban `shake` keyframes, and preserve non-kinetic inset border, tint, or `<= 150ms` opacity dissolve feedback.
<!-- rule-id: UIM-INV-03 -->
- **INV-03 Mid-flight interruptibility.** Keep `pointer-events: auto` on active interactive elements and retarget live position `x(t)` and velocity `v(t)` without visual snapback.
<!-- rule-id: UIM-INV-04 -->
- **INV-04 High-stakes trust calibration.** Gate irreversible actions (payments, deletions, deployments) behind a `350ms` to `450ms` confirmation transition.
<!-- rule-id: UIM-INV-05 -->
- **INV-05 Bulk historical stillness.** Render initial lists and message histories in `0ms`; animate only newly appended items gated by `isNew === true`.
<!-- rule-id: UIM-INV-06 -->
- **INV-06 SSR hydration parity.** Render identical JSX tags across SSR and client hydration without branching on `useReducedMotion()`; express overrides via `data-motion-*` attributes and CSS media queries.
<!-- rule-id: UIM-INV-07 -->
- **INV-07 Above-the-fold LCP visibility.** Paint primary hero `<h1>` and hero media at non-zero opacity from frame zero (`0ms` delay); never gate above-the-fold LCP behind JS `IntersectionObserver` or `opacity: 0` stagger delays.
<!-- rule-id: UIM-INV-08 -->
- **INV-08 Offscreen ambient suspension.** Pause infinite marquees and ambient loops via `IntersectionObserver` and `document.visibilitychange`, capping each `100dvh` viewport to at most 1 focal sequence and 1 ambient layer.
<!-- rule-id: UIM-INV-09 -->
- **INV-09 Directional spatial topology.** Derive `--direction` (`1` or `-1`) from ordinal tab or step deltas along the true navigation axis.
<!-- rule-id: UIM-INV-10 -->
- **INV-10 Zero-reflow counters and scroll lock.** Apply `font-variant-numeric: tabular-nums` to animated numbers and `scrollbar-gutter: stable` on `:root`.
<!-- rule-id: UIM-INV-11 -->
- **INV-11 Anchored form-shell stillness.** Never apply `active:scale-*` or geometric transforms to form control shells that anchor overlays (select, combobox, datepicker triggers) or track boundaries (switch, slider). Restrict tactile press feedback to interior elements (chevron rotation, switch thumb horizontal stretching with directional origin) and non-layout `border-color`, `background-color`, or `box-shadow` transitions (`motion-reduce:transition-none`).

## The build sequence

### Step 1. Frequency gate and purpose classification

Classify interaction frequency and sanctioned purpose (`feedback`, `spatial-consistency`, `state-indication`, `jarring-prevention`, `explanation`, `trust-calibration`, or `delight`). In Author mode, write `.agents/state/ui-motion/${UIM_RUN_ID}/gate.json` before authoring code:

| Interaction tier | Motion budget |
|---|---|
| High-frequency utility (`100+` daily triggers, shortcuts, table cells) | Disqualified (`0ms` instant toggle; `"eligible": false`, `"primitive": "none"`) |
| Command palettes and search modals | `0ms` open or `<= 120ms` opacity dissolve; `120ms` opacity exit fade |
| Context menus and list selection | `0ms` open; `120ms` opacity exit fade only |
| Frequent micro-interactions (`10` to `99` daily triggers, buttons, switches) | `100ms` to `160ms` compositor transition |
| Occasional overlays (modals, drawers, popovers) | `150ms` to `300ms` compositor transition |
| Stacked toast notifications | `400ms` compositor settle with `ease` (`cubic-bezier(0.25, 0.1, 0.25, 1)`) |
| High-stakes or narrative (payments, hero curtains, scroll storytelling) | `350ms` to `450ms` confirmation; `600ms` to `900ms` editorial reveals |

When disqualified, record `"eligible": false`, `"max_duration_ms": 0`, and `"primitive": "none"`, emit `0ms` static markup with synchronous focus handling, skip Steps 2 through 4, and proceed directly to Step 5.

Completion criterion. `python3 "${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py" author "${UIM_RUN_ID}"` exits with status 0 for disqualified utility gates or `grep -En 'frequency_tier' .agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` exits with status 0 in Audit mode.

### Step 2. Tool selection

Select the lowest-overhead capable primitive and record `"primitive"` in `gate.json`:

| Mechanism | Primitive |
|---|---|
| Hover, press, opacity, or fixed-endpoint snap | CSS `transition` with `--ease-out` or `@supports`-gated `--spring-snappy` |
| Mount and Top Layer exit without JS runtime | CSS `@starting-style` with `transition-behavior: allow-discrete` and `overlay <dur> allow-discrete` |
| Shared-element container or pill morph | Sampled-keyframe inverse-scale FLIP (`last.width > 0` guard) or feature-detected `document.startViewTransition()` |
| Scroll-linked scrub or viewport reveal | `@supports (animation-timeline: view())` inside `prefers-reduced-motion: no-preference`, or one-shot `IntersectionObserver` |
| Programmatic compositor keyframes | WAAPI `element.animate()` (`<= 8` active), `composite: "replace"`, no persistent `fill: "forwards"`, guarded `commitStyles()` + `cancel()` |
| Continuous pointer physics or gesture springs | Fixed-timestep `requestAnimationFrame` 240Hz accumulator solver or `motion-dev` |

Completion criterion. `python3 -c 'import json,pathlib; d=json.loads(pathlib.Path(".agents/state/ui-motion/'"${UIM_RUN_ID}"'/gate.json").read_text()); assert d.get("primitive") in ("none","css-transition","starting-style","flip","view-transition","scroll-timeline","intersection-observer","waapi","raf-spring","motion-dev")'` exits with status 0 in Author mode, or `grep -En 'primitive' .agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` exits with status 0 in Audit mode.

### Step 3. Hardware acceleration and property scoping

- **Compositor properties and `will-change`.** Animate only `transform`, `opacity`, `clip-path: inset()`, SVG `stroke-dashoffset` (`pathLength="1"`), and registered `@property` `<angle>` or `<length>` tokens. Ban layout and blur tweens (`width`, `height`, `margin`, `padding`, `top`, `left`, `right`, `bottom`, `background-position`, `backdrop-filter`, `grid-template-rows`). Scope `will-change: transform` to active sequences, clear it on completion, and rest at `transform: none`.
- **Sticky containment and blur cap.** Use `overflow: clip` (never `overflow: hidden`) on sticky stages. Keep `backdrop-filter: blur()` static at `<= 16px` and never nest blur inside translating layers.
- **Entry scale and asymmetric exits.** Start below-the-fold scale entrances at `scale(0.95)` with `opacity: 0`; never use `scale(0)`. Run exits at `0.7x` entrance duration (`<= 8px` travel) and sequence panel swaps as exit (`90ms`) before enter (`160ms`).
- **Origin, spotlight isolation, and hover gating.** Anchor popovers with `transform-origin: var(--transform-origin, center)`. Measure magnetic pull (`<= 8px` clamp) on a stationary outer wrapper (`ResizeObserver` + passive `scroll`, zero reads in `pointermove`). Register spotlight `--sx`/`--sy` via `@property` with `inherits: false` and translate a `2 * radius` radial layer. Wrap `:hover` in `@media (hover: hover) and (pointer: fine)` and apply `:active:not(:disabled):not([aria-disabled="true"]) { transform: scale(0.97); }` with `touch-action: manipulation`.
- **Exit watchdog and View Transitions.** Gate DOM unmount on `transitionend` (`e.target === e.currentTarget`), `transitioncancel`, and a `duration + 34ms` watchdog. Set `::view-transition { pointer-events: none; }`, lock `width: 100%; height: 100%; object-fit: cover;` on `::view-transition-old(*), ::view-transition-new(*)`, catch `transition.ready.catch(() => {})`, call `skipTransition()` on overlap, and clear `view-transition-name` in `finally`.

Completion criterion. `python3 "${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py" author "${UIM_RUN_ID}" <target-files>` exits with status 0 in Author mode, or `grep -En 'Compositor|will-change|layout' .agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` exits with status 0 in Audit mode.

### Step 4. Easing curves, stagger ceilings, and ProMotion synchronization

```css
:root {
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --ease-in: cubic-bezier(0.32, 0, 0.67, 0);
  --ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);
  --ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);
  --ease-quintic: cubic-bezier(0.22, 1, 0.36, 1);
  --ease-expo: cubic-bezier(0.16, 1, 0.3, 1);
  --spring-snappy: var(--ease-out);
  --spring-expressive-fast: cubic-bezier(0.42, 1.67, 0.21, 0.90);
  --spring-expressive-default: cubic-bezier(0.38, 1.21, 0.22, 1.00);
  --spring-expressive-slow: cubic-bezier(0.39, 1.29, 0.35, 0.98);
}

@supports (animation-timing-function: linear(0, 1)) {
  :root {
    --spring-snappy: linear(0, 0.009, 0.035 2.1%, 0.141, 0.281 6.7%, 0.723 12.9%, 0.938 16.7%, 1.017, 1.077, 1.121, 1.149 24.3%, 1.159, 1.163, 1.161, 1.154 29.9%, 1.129 32.8%, 1.051 39.6%, 1.017 43.1%, 0.991, 0.977 51%, 0.974 53.8%, 0.975 57.1%, 0.997 69.8%, 1.003 76.9%, 1.004 83.8%, 1);
    --spring-expressive-fast: linear(0, 0.0693, 0.2324, 0.4331, 0.6316, 0.8032, 0.9359, 1.0272, 1.0808, 1.104, 1.1051, 1.0923, 1.0724, 1.0507, 1.0305, 1.014, 1.0019, 0.994, 0.9899, 0.9886, 0.9893, 0.9911, 0.9933, 0.9956, 0.9976, 0.9992, 1.0002, 1.0009, 1);
    --spring-expressive-default: linear(0, 0.0513, 0.1729, 0.3262, 0.4843, 0.6304, 0.7552, 0.8551, 0.9302, 0.983, 1.0171, 1.0363, 1.0447, 1.0456, 1.0419, 1.0356, 1.0283, 1.0212, 1.0148, 1.0095, 1.0053, 1.0022, 1.0001, 0.9988, 0.9981, 0.9979, 0.9979, 0.9982, 1);
    --spring-expressive-slow: linear(0, 0.0418, 0.1419, 0.2705, 0.4068, 0.5375, 0.6544, 0.7538, 0.8346, 0.8976, 0.9447, 0.9782, 1.0007, 1.0147, 1.0222, 1.0251, 1.025, 1.023, 1.02, 1.0166, 1.0132, 1.01, 1.0073, 1.005, 1.0032, 1.0019, 1.0009, 1.0002, 1);
  }
}
```

- Separate Spatial springs from Effects curves. Apply underdamped `@supports`-gated `--spring-expressive-fast` (`400ms`), `--spring-expressive-default` (`500ms`), `--spring-expressive-slow` (`620ms`), or `--spring-snappy` to spatial properties (`transform`, `clip-path`, `border-radius`) while keeping effects (`opacity`, `color`, `background-color`) critically damped on `--ease-out` / `--ease-in` (never bounce opacity). Use `ease` (`400ms`) for stacked toasts and `linear` strictly for scroll-scrubbed timelines.
- Cap cumulative stagger via $D(i) = D_{\max}(1-e^{-ki})$ at $D_{\max} = 450\text{ms}, k = 0.28$ (bento/lists) or $D_{\max} = 700\text{ms}, k = 0.24$ (hero display words), assigning `0ms` to offscreen items and `0ms` delay to the LCP `<h1>`.
- Calibrate springs (`mass: 1`) to `{ stiffness: 420, damping: 41 }` (critically damped switches/tabs, $\zeta = 1.0$), `{ stiffness: 400, damping: 32 }` (tactile press/spotlight, $\zeta = 0.80$), `{ stiffness: 300, damping: 30 }` (overlays/FLIP, $\zeta = 0.87$), and `{ stiffness: 320, damping: 25 }` (flick detents, $\zeta = 0.70$).
- Filter gesture velocity over a `40ms` ring buffer, zero after `45ms` idle, clamp to `[-3500, 3500]` px/s, project snap detents via `projected = offset + velocity * 0.12`, damp boundary overscroll with `dim * (1 - 1 / ((Math.abs(overscroll) * 0.55) / dim + 1))`, and release capture on `pointerup`, `pointercancel`, and `lostpointercapture`.
- For spring/physics `rAF` loops, clamp `dt = Math.min((now - prev) / 1000, 0.032)`, integrate via semi-implicit Euler in fixed `1 / 240` second accumulator steps, and cancel `rAF` once settled.

Completion criterion. `python3 "${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py" author "${UIM_RUN_ID}" <target-files>` exits with status 0 in Author mode, or `grep -En 'easing|spring|stagger' .agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` exits with status 0 in Audit mode.

### Step 5. Accessibility, split-text parity, and SSR hydration

```css
@media (prefers-reduced-motion: reduce) {
  *, ::before, ::after {
    animation-duration: 0.01ms !important;
    animation-delay: 0ms !important;
    animation-iteration-count: 1 !important;
    animation-timeline: auto !important;
    transition-duration: 0.01ms !important;
    transition-delay: 0ms !important;
    scroll-behavior: auto !important;
  }
  [data-motion-feedback="active"],
  [data-state="open"],
  [aria-expanded="true"],
  [aria-pressed="true"] {
    box-shadow: inset 0 0 0 2px currentColor;
  }
  [data-motion-editorial] {
    animation: none !important;
    transition-property: opacity !important;
    transition-duration: 140ms !important;
    transform: none !important;
    clip-path: none !important;
  }
  [data-motion-ambient] {
    animation: none !important;
  }
  [data-motion-spinner] {
    animation-duration: 1600ms !important;
    animation-iteration-count: infinite !important;
  }
}
```

- Render identical SSR and client DOM tags without branching on `useReducedMotion()`.
- On split-text headlines, set the complete string in `aria-label` on the parent heading, set `aria-hidden="true"` on visual spans, and wrap words in `white-space: nowrap`.
- Scope `transform: none !important` strictly inside `[data-motion-editorial]` so structural centering transforms remain intact.
- Call `.focus({ preventScroll: true })` synchronously inside the user-activation event on open (with `inert` on background content), and restore focus to the invoking trigger on close.

Completion criterion. `python3 "${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py" author "${UIM_RUN_ID}" <target-files>` exits with status 0 in Author mode, or `grep -En 'prefers-reduced-motion|vestibular|focus' .agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` exits with status 0 in Audit mode.

### Step 6. Final verification and mode exit

- In Author mode, run Step 1 and Step 5 checks unconditionally, plus Steps 2 through 4 checks when `"eligible": true` in `gate.json`.
- In Audit mode, confirm `.agents/state/ui-motion/${UIM_RUN_ID}/audit-findings.md` and `docs/plans/ui-motion-${UIM_RUN_ID}-plan.md` exist with non-zero byte size and halt without mutating source files.

Completion criterion. `python3 "${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py" author "${UIM_RUN_ID}" <target-files>` exits with status 0 in Author mode, or `python3 "${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py" audit "${UIM_RUN_ID}" docs/plans/ui-motion-${UIM_RUN_ID}-plan.md` exits with status 0 in Audit mode.

## Boundary isolation

All edits obey the `<HARD-GATE>` Write-Target Boundary at the top of this file. Never touch business logic, API calls, database schemas, state reducers, or semantic ARIA roles.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| UIM-01 | Transition all | Uses `transition: all` shorthand in stylesheets | Animates layout and paint properties and drops frames | Name exact properties (`transform`, `opacity`) |
| UIM-02 | Scale-zero mount | Starts entrance transitions at `transform: scale(0)` | Collapses element to a point and exaggerates travel | Use `scale(0.95)` paired with opacity |
| UIM-03 | Ease-in entrance | Applies `ease-in` to interactive entrances | Delays initial velocity and feels unresponsive | Use `var(--ease-out)` for entrances and `var(--ease-in)` for exits |
| UIM-04 | Keyboard motion delay | Animates shortcuts, command palettes, or arrow keys | Forces keyboard users to wait on visual transitions | Apply `0ms` state toggle and synchronous `.focus({ preventScroll: true })` |
| UIM-05 | Vestibular shake | Uses horizontal `shake` keyframes for errors | Triggers vestibular nausea and violates safety | Replace oscillation with inset border highlight or tint |
| UIM-06 | Feedback erasure | Strips all state cues under `prefers-reduced-motion` | Leaves users uncertain whether input registered | Preserve inset border highlight or tint on active states |
| UIM-07 | Input pointer lock | Sets `pointer-events: none` on moving controls | Blocks mid-flight retargeting and drops input | Keep `pointer-events: auto` and retarget live state |
| UIM-08 | Zero-ms high stakes | Completes payments or deletions in `0ms` | Induces distrust from imperceptible state flips | Use `350ms` to `450ms` confirmation transition |
| UIM-09 | Layout property tween | Animates `width`, `height`, `margin`, `padding`, `top`, `left`, or `grid-template-rows` | Forces main-thread relayout every frame | Animate `transform`, `opacity`, or `clip-path: inset()` |
| UIM-10 | Unclamped RAF delta | Integrates physics with raw `rAF` delta or explicit Euler | Explodes velocity on tab wake or diverges under stiffness | Clamp `dt <= 0.032s` with `1 / 240` second accumulator steps |
| UIM-11 | Ungated touch hover | Applies `:hover` outside pointer media queries | Sticks hover states after touch taps | Wrap in `@media (hover: hover) and (pointer: fine)` |
| UIM-12 | Global transform reset | Declares `transform: none !important` globally in reduced motion | Breaks structural positioning transforms | Scope `transform: none !important` strictly to `[data-motion-editorial]` |
| UIM-13 | Unguarded DOM unmount | Removes exiting nodes without cancel or timeout fallback | Leaks orphaned nodes on aborted transitions | Filter `e.target === e.currentTarget`, handle `transitioncancel`, set `duration + 34ms` watchdog |
| UIM-14 | Static view-transition | Hardcodes identical `view-transition-name` across items | Throws `InvalidStateError` and aborts morph | Scope tokens dynamically, catch `ready`, clear in `finally` |
| UIM-15 | Hydration tag branch | Swaps JSX tags via `useReducedMotion()` on initial render | Causes hydration mismatches and stuck `opacity: 0` | Render identical DOM trees with `data-motion-*` CSS overrides |
| UIM-16 | Bulk history stagger | Animates initial render of historical lists or logs | Stalls paint and delays access to existing data | Render initial history in `0ms`; gate new items on `isNew === true` |
| UIM-17 | Hero LCP opacity lock | Hides above-the-fold `<h1>` at `opacity: 0` behind JS or delay | Delays Largest Contentful Paint | Keep LCP text visible at frame zero with `0ms` delay |
| UIM-18 | Unbounded linear stagger | Multiplies index by fixed `60ms` to `100ms` across large sets | Stretches reveals past 2 seconds | Use $D_{\max}(1-e^{-ki})$ capped at `450ms` (grid) or `700ms` (hero) |
| UIM-19 | Overflow-hidden sticky break | Sets `overflow: hidden` on sticky scroll containers | Disables descendant `position: sticky` | Replace `overflow: hidden` with `overflow: clip` |
| UIM-20 | Inherited spotlight vars | Updates `--sx`/`--sy` without `inherits: false` or uses `50%` on oversized layers | Recalculates child styles or offsets spotlight center from cursor | Register `@property` with `inherits: false` and center a `2 * radius` layer |
| UIM-21 | Unlabeled split-text | Splits headings into `<span>` nodes without `aria-label` | Causes screen readers to spell letter by letter | Set `aria-label` on heading and `aria-hidden="true"` on spans |
| UIM-22 | Unpaused offscreen ambient | Runs infinite loops offscreen or in hidden tabs | Wastes battery and violates WCAG 2.2.2 | Gate loops with `IntersectionObserver` and `document.visibilitychange` |
| UIM-23 | Permanent `will-change` | Leaves `will-change: transform` on idle cards | Exhausts GPU VRAM and blurs text | Apply during active motion and clear on completion |
| UIM-24 | Moving-node rect read | Calls `getBoundingClientRect()` inside `pointermove` or on moving node | Causes layout thrash and pointer feedback jitter | Cache rect on stationary wrapper via `ResizeObserver` and `pointerenter` |
| UIM-25 | Naive 2-frame FLIP scale | Interpolates parent `scale(s)` and child `scale(1/s)` in 2 keyframes | Warps child glyphs mid-flight and divides by zero on collapsed nodes | Guard `last.width > 0` and sample `>= 12` reciprocal keyframes |
| UIM-26 | Overlapping panel swap | Fades outgoing and incoming panels simultaneously | Creates muddy text overlap | Exit outgoing (`90ms`) before entering incoming (`160ms`) |
| UIM-27 | Animated blur or missing gutter | Tweens `backdrop-filter: blur()` or omits `scrollbar-gutter: stable` | Triggers per-frame blur readbacks and horizontal modal jump | Keep blur static (`<= 16px`), animate `opacity`, set `scrollbar-gutter: stable` |
| UIM-28 | Numeric layout jitter | Animates counters without tabular figures | Shifts sibling geometry on every tick | Apply `font-variant-numeric: tabular-nums` |
| UIM-29 | Unstoppable scroll timeline | Uses `animation-timeline: view()` without reduced-motion reset | Scroll motion keeps running under `prefers-reduced-motion: reduce` | Gate with `prefers-reduced-motion: no-preference` and reset `animation-timeline: auto !important` |
| UIM-30 | Missing Top Layer overlay | Uses `@starting-style` with `display` but omits `overlay allow-discrete` | Clips `<dialog>` and `[popover]` exits at frame zero | Include `overlay <dur> allow-discrete` in transition list |
| UIM-31 | Anchored trigger scaling | Applies `active:scale-*` to select, combobox, or datepicker triggers | Corrupts getBoundingClientRect measurements in Popper and flashes squished frames | Confine active scale to push buttons and transition interior chevron only |
| UIM-32 | Timid flat ease default | Uses plain `--ease-out`, `2px` travel, or raw `animate-pulse` on expressive spatial controls, icon swaps, and loaders | Feels generic and lifeless compared to spring physics and optical focus-snap transitions | Pair `--spring-expressive-*` spatial overshoot with optical `blur(4px)` icon or modal morphs and GPU `translate3d` specular sweeps |

## Quick audit checklist

| Check | Passing condition |
|---|---|
| Frequency gate | Interaction tier classified; `0ms` utility skips Steps 2 to 4 and sets `"primitive": "none"` |
| Hardware acceleration | Compositor-only properties, `@property` spotlight isolation, `overlay allow-discrete` on Top Layer exits |
| Landing and FLIP craft | LCP `<h1>` visible at frame zero, sub-linear stagger cap, sampled inverse FLIP scale, cached wrapper rect |
| Reduced motion | `animation-timeline: auto !important`, zeroed delay and duration, scoped `[data-motion-editorial]` reset |
| Physics stability | Clamped `dt <= 0.032s`, `1 / 240` second accumulator steps, `pointercancel` cleanup, `0.12s` projection |
| Verification exit | `"${UIM_SKILL_DIR:-skills/ui-motion}/scripts/verify_motion.py"` exits 0 on designated run artifacts |
