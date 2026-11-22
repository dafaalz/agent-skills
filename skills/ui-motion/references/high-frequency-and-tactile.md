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
