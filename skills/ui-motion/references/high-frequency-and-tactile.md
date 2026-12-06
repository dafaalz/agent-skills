# High-frequency and tactile micro-interactions

Engineering reference for high-frequency utility controls, keyboard execution, tactile feedback, and sub-frame layout stability.

## 1. Canonical micro-distances and duration budgets

| Travel Class | Pixel Range | Sanctioned Use Cases | Duration Range |
|---|---|---|---|
| Inset feedback | `1px` | Active borders, selection tints, pressed ring inset | `80ms` to `120ms` |
| Tactile nudge | `2px` to `4px` | Button press travel, icon shifts, tab indicator marks | `100ms` to `140ms` |
| Floating offset | `4px` to `8px` | Popover reveals, tooltip floating separation, badge pops | `120ms` to `160ms` |
| Maximum travel | `<= 8px` | Magnetic pull limit, card lift elevation | `140ms` to `180ms` |
| Peek travel | `12px` | Drawer peek, dismiss preview threshold | `160ms` to `200ms` |

## 2. Zero-JS CSS `linear()` snappy spring tokens

Use multi-stop `linear()` curves for tactile button snaps and tab switches without loading a JavaScript spring runtime:

```css
:root {
  --spring-snappy: var(--ease-out);
}

@supports (animation-timing-function: linear(0, 1)) {
  :root {
    --spring-snappy: linear(
      0, 0.009, 0.035 2.1%, 0.141, 0.281 6.7%, 0.723 12.9%, 0.938 16.7%,
      1.017, 1.077, 1.121, 1.149 24.3%, 1.159, 1.163, 1.161, 1.154 29.9%,
      1.129 32.8%, 1.051 39.6%, 1.017 43.1%, 0.991, 0.977 51%, 0.974 53.8%,
      0.975 57.1%, 0.997 69.8%, 1.003 76.9%, 1.004 83.8%, 1
    );
  }
}
```

### 2.1. Material 3 Expressive dual-track springs, optical icon morphs, and GPU sweeps

Never default expressive spatial controls, icon state swaps, or progress and skeleton loaders to flat `--ease-out` or generic `animate-pulse`. Separate spatial physics from optical effects so elements feel bold, weighted, and natural without opacity clipping or layout reflow:

1. **Dual-track Spatial vs Effects split.** Drive `transform`, `clip-path`, and `border-radius` with underdamped CSS `linear()` springs (`--spring-expressive-fast` `k=800, z=0.58, 400ms` for icons, chevrons, dots, badges, and drag handles; `--spring-expressive-default` `k=380, z=0.70, 500ms` for modals, accordions, alerts, and progress fills; `--spring-expressive-slow` `k=200, z=0.76, 620ms` for large sheets). Keep `opacity`, `color`, and `background-color` on critically damped `--ease-out` (`200ms`) and `--ease-in` (`140ms` to `180ms`) so alpha never overshoots.
2. **Zero-CLS optical icon cross-morph.** Stack outgoing and incoming icons inside one CSS Grid cell (`col-start-1 row-start-1`) and transition `transform`, `opacity`, and `filter` (`scale-[0.35] blur-[4px] opacity-0` to `scale-100 blur-0 opacity-100` over `380ms` to `400ms` `--spring-expressive-fast`) rather than swapping DOM nodes abruptly. Neutralize motion under `prefers-reduced-motion: reduce`.
3. **Compositor specular sweeps for loaders.** Replace flat `animate-pulse` and banned `background-position` tweens (`UIM-09`) on `Skeleton` and indeterminate `Progress` with a `::after` or indicator `translate3d(-100%, 0, 0)` to `translate3d(100%, 0, 0)` GPU sweep inside `overflow-clip`, collapsing to a calm static surface under `prefers-reduced-motion: reduce`.

```tsx
// Compliant zero-CLS optical icon cross-morph (CopyButton / status swap)
<span className="grid place-items-center" aria-hidden="true">
  <Copy className={`col-start-1 row-start-1 size-4 transition-[transform,opacity,filter] duration-[380ms] ease-[var(--spring-expressive-fast,var(--spring-snappy))] motion-reduce:transition-none ${copied ? "scale-[0.35] -rotate-12 opacity-0 blur-[4px]" : "scale-100 rotate-0 opacity-100 blur-0"}`} />
  <Check className={`col-start-1 row-start-1 size-4 text-success transition-[transform,opacity,filter] duration-[400ms] ease-[var(--spring-expressive-fast,var(--spring-snappy))] motion-reduce:transition-none ${copied ? "scale-100 rotate-0 opacity-100 blur-0" : "scale-[0.35] rotate-12 opacity-0 blur-[4px]"}`} />
</span>
```

## 3. Anchored form-shell stillness (INV-11)

Never apply `active:scale-*` or geometric transforms to form control shells that anchor overlays (select, combobox, datepicker triggers). On `pointerdown`, `:active` scaling shrinks `getBoundingClientRect()` during Popper or Floating UI measurement, flashing a squished frame on portal mount:

```tsx
// Compliant dropdown trigger: feedback confined to interior chevron & colors
export function DropdownTrigger({ isOpen, label }: { isOpen: boolean; label: string }) {
  return (
    <button
      type="button"
      role="combobox"
      aria-expanded={isOpen}
      className="flex items-center gap-2 border bg-white px-3 py-2 text-sm transition-[border-color,background-color] duration-150 ease-[var(--ease-out)]"
    >
      <span>{label}</span>
      <span
        aria-hidden="true"
        className={`inline-block transition-transform duration-150 ease-[var(--ease-out)] motion-reduce:transition-none ${isOpen ? "rotate-180" : "rotate-0"}`}
      >
        ▾
      </span>
    </button>
  );
}
```

### 3.1. Tactile toggle switch and slider thumb dynamics

While outer form control shells and switch tracks must remain geometrically stationary (`active:scale-*` banned per `INV-11`), interior thumb indicators must provide dynamic tactile press and hold feedback rather than remaining static rigid circles:

1. **Active hold capsule stretching.** When pressed and held (`group-active/switch:`), stretch the thumb horizontally (`scale-x-[1.22]`) and compress slightly vertically (`scale-y-[0.94]`).
2. **Directional transform anchoring.** Anchor unchecked thumbs to `origin-left` (`rtl:origin-right`) so they expand forward into the track without clipping the outer boundary. Anchor checked thumbs to `origin-right` (`rtl:origin-left`) so they expand backward into the track.
3. **Mechanical spring overshoot.** Use snappy spring curves (`cubic-bezier(0.34, 1.4, 0.64, 1)`) with `200ms` duration instead of flat exponential eases, producing an authentic settling overshoot of approximately 10% when released.
4. **Fluid track blooming.** Pair thumb travel with a `200ms` track background color transition (`cubic-bezier(0.16, 1, 0.3, 1)`) and subtle press depth (`group-active/switch:data-[state=checked]:bg-primary/95`).
5. **Vestibular safety.** Neutralize all transform deformation under reduced motion (`motion-reduce:transition-none motion-reduce:transform-none`).

```tsx
// Compliant tactile switch with interior thumb morphing
export const switchVariants = cva(
  "group/switch relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border-2 border-transparent transition-[background-color,border-color,box-shadow] duration-200 ease-[cubic-bezier(0.16,1,0.3,1)] data-[state=checked]:bg-primary data-[state=unchecked]:bg-input group-active/switch:data-[state=checked]:bg-primary/95 motion-reduce:transition-none"
);

export const switchThumbVariants = cva(
  "pointer-events-none block size-5 rounded-full bg-background shadow-xs transition-[transform,scale,background-color,box-shadow] duration-200 ease-[cubic-bezier(0.34,1.4,0.64,1)] data-[state=unchecked]:translate-x-0 data-[state=unchecked]:origin-left rtl:data-[state=unchecked]:origin-right data-[state=checked]:origin-right rtl:data-[state=checked]:origin-left data-[state=checked]:translate-x-5 rtl:data-[state=checked]:-translate-x-5 group-active/switch:scale-x-[1.22] group-active/switch:scale-y-[0.94] group-active/switch:shadow-sm motion-reduce:transition-none motion-reduce:transform-none"
);
```

### 3.2. Tactile toggle buttons and multi-select chips

Do not leave standalone toggle buttons (`aria-pressed`) or independent multi-select toggle group chips as flat color-only swaps. Pair press feedback with compositor-safe tactile physics:

1. **Press compression and spring rebound.** Never over-shrink toggle buttons below `scale(0.95)`; compress to `scale(0.97)` on `:active:not(:disabled)` within `75ms` to `80ms` (`--ease-out`) and release over `160ms` (`--ease-out`) or `240ms` to `280ms` (`--spring-snappy`, low bounce).
2. **Interior icon micro-scale.** Give child SVG icons a subtle active latch (`scale-[1.08]` to `scale-[1.12]` on `data-[state=on]`, `scale-[0.9]` on press) so state transitions feel physical without shifting button geometry.
3. **Single-select track stillness (`UIM-INV-11`).** Inside a single-select toggle group backed by a sliding pill indicator, keep the outer button shell stationary (`enabled:active:scale-100`) so pill alignment stays pixel-locked, confining press feedback to interior icons and the sliding pill.
4. **Reduced-motion fallback (`UIM-INV-02`).** Neutralize all transform and icon scale motion under `prefers-reduced-motion: reduce` while preserving a crisp active border or inset ring (`motion-reduce:data-[state=on]:ring-1 motion-reduce:data-[state=on]:ring-inset`).

## 4. Pointer ergonomics, hover gating, and haptics

- **Hover isolation.** Wrap all `:hover` transforms in `@media (hover: hover) and (pointer: fine)` to prevent stuck hover states on touch taps.
- **Touch action.** Apply `touch-action: manipulation` to all interactive controls to eliminate the 300ms mobile tap delay.
- **Semantic haptics.** On devices supporting haptic feedback (iOS Taptic Engine via WebKit WebHaptics or native bridges):
  - `light`: Button tap, tab selection, checkbox toggle.
  - `medium`: Long press trigger, drawer detent latch.
  - `warning` / `error`: Form validation failure, destructive action threshold.

## 5. Tabular numerals and scrollbar gutter stability

- **Counters and countdowns.** Always apply `font-variant-numeric: tabular-nums` to animated numbers to prevent sibling layout reflow.
- **Modal and overlay scroll locks.** Declare `scrollbar-gutter: stable` on `:root` to prevent layout jumps when removing window scrollbars.

## 6. Zero-latency keyboard execution (INV-01)

Keyboard shortcuts, command palettes, and arrow navigation (`Cmd+K`, `Esc`, `Tab`, `Arrow`) must execute in `0ms` without entrance transitions. Call `.focus({ preventScroll: true })` synchronously inside the event handler.
