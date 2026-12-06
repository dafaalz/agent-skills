# Component choreography and layout orchestration

Engineering reference for overlay mount/unmount lifecycles, Top Layer transitions, WAAPI accordions, and FLIP layout projections.

## 1. Top Layer transitions and `@starting-style` (UIM-30)

Native `<dialog>` and `[popover]` elements require `overlay allow-discrete` and `transition-behavior: allow-discrete` so exit animations complete before DOM removal:

```css
dialog[open] {
  opacity: 1;
  transform: scale(1);
  transition: opacity 180ms var(--ease-out), transform 180ms var(--ease-out), overlay 180ms allow-discrete, display 180ms allow-discrete;
}

@starting-style {
  dialog[open] {
    opacity: 0;
    transform: scale(0.95);
  }
}

dialog:not([open]) {
  opacity: 0;
  transform: scale(0.95);
  transition: opacity 120ms var(--ease-in), transform 120ms var(--ease-in), overlay 120ms allow-discrete, display 120ms allow-discrete;
}
```

## 2. Zero-reflow Compositor Accordion recipe

Avoid animating `grid-template-rows: 0fr -> 1fr` because it triggers main-thread layout recalculation on every frame. Use WAAPI `clip-path: inset()` paired with subtle vertical transform:

```tsx
// Trade-off note: clip-path: inset() is 100% compositor-accelerated (zero reflow).
// In stacked FAQ lists, siblings below this panel will snap position on mount/unmount
// unless siblings are simultaneously coordinated via a FLIP layout transition.
export function CompositorAccordion({ title, children }: { title: string; children: React.ReactNode }) {
  const [open, setOpen] = React.useState(false);
  const [mounted, setMounted] = React.useState(false);
  const panelRef = React.useRef<HTMLDivElement>(null);
  const animRef = React.useRef<Animation | null>(null);

  React.useLayoutEffect(() => {
    const el = panelRef.current;
    if (!el || !mounted) return;
    animRef.current?.cancel();
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      if (!open) setMounted(false);
      return;
    }
    const frames: Keyframe[] = open
      ? [
          { clipPath: "inset(0 0 100% 0)", opacity: 0, transform: "translate3d(0, -6px, 0)" },
          { clipPath: "inset(0 0 0% 0)", opacity: 1, transform: "translate3d(0, 0, 0)" },
        ]
      : [
          { clipPath: "inset(0 0 0% 0)", opacity: 1, transform: "translate3d(0, 0, 0)" },
          { clipPath: "inset(0 0 100% 0)", opacity: 0, transform: "translate3d(0, -6px, 0)" },
        ];
    const duration = open ? 220 : 154; // 0.7x asymmetric exit
    const anim = el.animate(frames, { duration, easing: "cubic-bezier(0.16, 1, 0.3, 1)", composite: "replace" });
    animRef.current = anim;
    const watchdog = window.setTimeout(() => { if (!open) setMounted(false); }, duration + 34);
    anim.finished.then(() => { if (!open) setMounted(false); }).catch(() => {}).finally(() => clearTimeout(watchdog));
    return () => { clearTimeout(watchdog); anim.cancel(); };
  }, [open, mounted]);

  return (
    <div className="overflow-clip border-b">
      <button type="button" aria-expanded={open} onClick={() => { if (!open) setMounted(true); setOpen((v) => !v); }} className="w-full py-4 text-left">
        {title}
      </button>
      {mounted && <div ref={panelRef} className="overflow-clip pb-4">{children}</div>}
    </div>
  );
}
```

## 3. Division-by-zero safe FLIP keyframe generator

When animating expanding or collapsing containers, guard against `0` dimensions to avoid invalid `scale(Infinity)` CSS transforms:

```ts
export interface FlipFrames { outer: Keyframe[]; inner: Keyframe[]; }

export function buildReciprocalFlipFrames(first: DOMRect, last: DOMRect, samples = 16): FlipFrames | null {
  if (first.width <= 0 || first.height <= 0 || last.width <= 0 || last.height <= 0) {
    return null; // Prevent division by zero
  }
  const dx = first.left - last.left;
  const dy = first.top - last.top;
  const sx0 = first.width / last.width;
  const sy0 = first.height / last.height;
  const outer: Keyframe[] = [];
  const inner: Keyframe[] = [];

  for (let i = 0; i <= samples; i++) {
    const t = i / samples;
    const p = 1 - Math.pow(1 - t, 3); // cubic ease-out
    const x = dx * (1 - p);
    const y = dy * (1 - p);
    const sx = sx0 + (1 - sx0) * p;
    const sy = sy0 + (1 - sy0) * p;
    outer.push({ transform: `translate3d(${x}px, ${y}px, 0) scale(${sx}, ${sy})` });
    inner.push({ transform: `scale(${1 / sx}, ${1 / sy})` });
  }
  return { outer, inner };
}
```

## 4. Dynamic sliding pill indicators (tabs and single-select toggle groups)

Implement sliding pill or underline indicators on a stationary `relative` tablist or single-select toggle group container using `MutationObserver` (for headless `data-state="active"` or `data-state="on"` updates) and `ResizeObserver` with four production guards:

1. **Zero-ms initial paint (`UIM-INV-05`).** Track first measurement with a ref so the first paint snaps instantly (`transition-none`) and only subsequent selection changes animate (`duration-200 ease-[var(--ease-out)] motion-reduce:transition-none`).
2. **SSR and zero-dimension fallback (`UIM-INV-06`).** Guard `tabRect.width <= 0 || tabRect.height <= 0` (SSR and jsdom) and expose `data-indicator-ready="false"` so CSS fallback active styling stays visible until real DOM geometry exists, and hide the sliding indicator under `forced-colors:hidden`.
3. **Physical anchor for `translate3d` RTL parity.** Because `tabRect.left - listRect.left` measures physical offset from the left edge, anchor the sliding element with `left-0 top-0` (never logical `start-0`) so `translate3d(x, y, 0)` aligns accurately in both LTR and `dir="rtl"`.
4. **Deselection in-place fade without ghost jump.** On optional-selection controls (such as single-select `ToggleGroup` where active state can become empty), track prior visibility in `wasVisibleRef`. Never reset the indicator to `(0, 0)` on deselect or slide from stale coordinates on re-select; preserve the last `rect` while fading `opacity` out (`transition-opacity duration-150`), and snap coordinates in place with opacity fade-in whenever `wasVisibleRef.current` was `false`.

```tsx
export function SlidingTabs({ tabs, activeId, onSelect }: { tabs: { id: string; label: string }[]; activeId: string; onSelect: (id: string) => void }) {
  const containerRef = React.useRef<HTMLDivElement>(null);
  const hasMeasuredRef = React.useRef(false);
  const [rect, setRect] = React.useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [animate, setAnimate] = React.useState(false);

  React.useLayoutEffect(() => {
    const container = containerRef.current;
    const activeEl = container?.querySelector<HTMLButtonElement>(`[data-tab-id="${activeId}"]`);
    if (!container || !activeEl) return;
    const cRect = container.getBoundingClientRect();
    const tRect = activeEl.getBoundingClientRect();
    if (tRect.width <= 0 || tRect.height <= 0) return;
    setRect({ x: tRect.left - cRect.left + container.scrollLeft, y: tRect.top - cRect.top + container.scrollTop, w: tRect.width, h: tRect.height });
    if (hasMeasuredRef.current) setAnimate(true);
    else hasMeasuredRef.current = true;
  }, [activeId]);

  return (
    <div ref={containerRef} data-indicator-ready={rect ? "true" : "false"} className="group/tabs-list relative inline-flex gap-1 border p-1">
      <span
        aria-hidden="true"
        style={rect ? { transform: `translate3d(${rect.x}px, ${rect.y}px, 0)`, width: `${rect.w}px`, height: `${rect.h}px` } : undefined}
        className={`pointer-events-none absolute left-0 top-0 z-0 bg-neutral-100 forced-colors:hidden ${rect ? "opacity-100" : "opacity-0"} ${animate ? "transition-[transform,width,height] duration-200 ease-[var(--ease-out)] motion-reduce:transition-none" : "transition-none"}`}
      />
      {tabs.map((tab) => (
        <button key={tab.id} data-tab-id={tab.id} data-state={tab.id === activeId ? "active" : "inactive"} onClick={() => onSelect(tab.id)} className="relative z-10 px-3 py-1 text-sm group-data-[indicator-ready=false]/tabs-list:data-[state=active]:bg-neutral-100">
          {tab.label}
        </button>
      ))}
    </div>
  );
}
```

## 5. View Transitions API contracts

1. **Overlay pointer lock.** Always declare `::view-transition { pointer-events: none; }`.
2. **Dimension locking.** Apply `width: 100%; height: 100%; object-fit: cover;` to `::view-transition-old(*)` and `::view-transition-new(*)`.
3. **Promise handling.** Catch transition failures silently: `transition.ready.catch(() => {})`.
4. **Collision prevention.** Discard concurrent transitions via `transition.skipTransition()`, and clear dynamic `view-transition-name` attributes inside a `finally` block.
