# Landing page and editorial motion choreography

Engineering reference for editorial showcases, hero LCP protection, smooth scroll orchestration, bounded magnetic controls, and sub-linear stagger decay.

## 1. Above-the-fold Hero LCP contract (INV-07)

1. Keep primary `<h1>` text and hero product media visible at non-zero opacity from frame zero (`0ms` delay) on initial HTML. Drive entrance via pure CSS `@keyframes` that complete within `650ms` without waiting for JS hydration.
2. Stagger hero sub-elements (headline, subcopy, primary CTA; omit pre-heading eyebrows) using fixed CSS custom property offsets (`--stagger-index: 0..3`) capped at `700ms` total span.
3. Never attach `IntersectionObserver` to elements inside the initial `100dvh` viewport fold.
4. For expressive kinetic hero typography (staggered line/word entrance, curved `<svg><textPath>` ribbons, subtle variable-weight or tracking response, or inline animated tokens inside `<h1>`), keep the headline rendered visibly and legibly at rest (never stuck at `opacity: 0`) and honor `prefers-reduced-motion`.

## 2. Sub-linear stagger formula

Linear staggers (`delay = index * stepMs`) feel sluggish after item 5. Use exponential decay so early items enter crisply while trailing items compress smoothly toward the ceiling:

$$\text{delay}(i) = D_{\max} \left(1 - e^{-k \cdot i}\right)$$

- **Bento grids and feature cards.** Set $D_{\max} = 450\text{ms}$ and $k = 0.28$. Item 0 starts at `0ms`, item 3 at `256ms`, item 8 at `402ms`, and offscreen items receive `0ms`.
- **Hero display words.** Set $D_{\max} = 700\text{ms}$ and $k = 0.24$. Split by word for body copy; reserve character-level staggers strictly for short display titles (`<= 24` characters).

## 3. Odd Haus showcase patterns: Parallax, reveals, and guide grids

- **Architectural guide grids.** Place fixed layout guide columns behind content with `pointer-events: none; fixed inset-0;` and subtle opacity borders (`rgba(55,55,55,0.2)`).
- **Parallax typography scrub.** For large display headlines, translate horizontally using scroll velocity. Declare `will-change: transform` only while within the viewport fold, and clamp horizontal displacement to viewport bounds.
- **Image container scale relaxation.** Wrap images in bounded containers (`overflow: clip; height: 125%;`) and scale from `scale(1.05)` down to `scale(1.0)` as scroll progresses through the viewport. Always use `overflow: clip` rather than `overflow: hidden` to avoid disabling descendant `position: sticky`.

## 4. Bounded magnetic button recipe (Odd Haus pattern)

Clamp magnetic displacement strictly to `<= 8px` to prevent cursor detachment, and drive physics via a 240Hz Euler accumulator loop without external animation libraries:

```tsx
export function MagneticButton({ label, icon, maxPullPx = 8, className = "", ...props }: { label: string; icon?: React.ReactNode; maxPullPx?: number; className?: string }) {
  const wrapRef = React.useRef<HTMLDivElement>(null);
  const btnRef = React.useRef<HTMLButtonElement>(null);
  const labelRef = React.useRef<HTMLSpanElement>(null);
  const iconRef = React.useRef<HTMLSpanElement>(null);

  React.useEffect(() => {
    const wrap = wrapRef.current;
    const btn = btnRef.current;
    if (!wrap || !btn) return;
    const fineHover = window.matchMedia("(hover: hover) and (pointer: fine)");
    const reduceMq = window.matchMedia("(prefers-reduced-motion: reduce)");
    let rect = wrap.getBoundingClientRect();
    let rafId = 0, last = 0, acc = 0;
    const s = { x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0 };
    const cap = Math.min(maxPullPx, 8); // Enforce <= 8px travel cap
    const STEP = 1 / 240;

    const refreshRect = () => { rect = wrap.getBoundingClientRect(); };
    window.addEventListener("scroll", refreshRect, { passive: true });

    const apply = (x: number, y: number, active: boolean) => {
      btn.style.transform = active ? `translate3d(${x}px, ${y}px, 0)` : "none";
      if (labelRef.current) labelRef.current.style.transform = active ? `translate3d(${x * (0.15 / 0.35)}px, ${y * (0.15 / 0.35)}px, 0)` : "none";
      if (iconRef.current) iconRef.current.style.transform = active ? `translate3d(${x * (0.20 / 0.35)}px, ${y * (0.20 / 0.35)}px, 0)` : "none";
    };

    const tick = (now: number) => {
      const dt = Math.min((now - last) / 1000, 0.032);
      last = now;
      acc += dt;
      while (acc >= STEP) {
        const ax = (s.tx - s.x) * 400 - s.vx * 32;
        const ay = (s.ty - s.y) * 400 - s.vy * 32;
        s.vx += ax * STEP; s.vy += ay * STEP;
        s.x += s.vx * STEP; s.y += s.vy * STEP;
        acc -= STEP;
      }
      if (Math.hypot(s.tx - s.x, s.ty - s.y) < 0.01 && Math.hypot(s.vx, s.vy) < 0.01) {
        s.x = s.tx; s.y = s.ty; s.vx = 0; s.vy = 0; rafId = 0;
        apply(s.x, s.y, s.tx !== 0 || s.ty !== 0);
        return;
      }
      apply(s.x, s.y, true);
      rafId = requestAnimationFrame(tick);
    };

    const start = () => { if (!rafId) { last = performance.now(); acc = 0; rafId = requestAnimationFrame(tick); } };
    const onMove = (e: PointerEvent) => {
      if (!fineHover.matches || reduceMq.matches) return;
      s.tx = Math.max(-cap, Math.min(cap, (e.clientX - (rect.left + rect.width / 2)) * 0.35));
      s.ty = Math.max(-cap, Math.min(cap, (e.clientY - (rect.top + rect.height / 2)) * 0.35));
      start();
    };
    const onReset = () => { s.tx = 0; s.ty = 0; start(); };

    wrap.addEventListener("pointermove", onMove);
    wrap.addEventListener("pointerleave", onReset);
    return () => { cancelAnimationFrame(rafId); window.removeEventListener("scroll", refreshRect); wrap.removeEventListener("pointermove", onMove); wrap.removeEventListener("pointerleave", onReset); };
  }, [maxPullPx]);

  return (
    <div ref={wrapRef} className="inline-block">
      <button ref={btnRef} type="button" data-motion="magnetic" className={`touch-manipulation transition-colors duration-150 active:scale-[0.97] ${className}`} {...props}>
        <span ref={labelRef} className="inline-block">{label}</span>
        {icon && <span ref={iconRef} className="inline-block ml-2" aria-hidden="true">{icon}</span>}
      </button>
    </div>
  );
}
```

## 5. Smooth scroll orchestrator recipe

Never hijack wheel scrolling on touch viewports, reduced-motion profiles, native CSS scroll timelines, or immediate-content formats (utility tools, news feeds, recipes, data views, and sidebar navigation menus must keep scrolling strictly native and immediate):

```ts
export function useScrollOrchestrator({ enableSmoothWheel = false, lerp = 0.1 } = {}) {
  React.useEffect(() => {
    if (!enableSmoothWheel) return;
    const reduceMq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const fineMq = window.matchMedia("(pointer: fine)");
    const nativeTimeline = CSS.supports("animation-timeline: scroll()");
    let rafId = 0, instance: any = null, cancelled = false;

    const teardown = () => { cancelAnimationFrame(rafId); rafId = 0; instance?.destroy(); instance = null; };

    const boot = async () => {
      teardown();
      if (reduceMq.matches || !fineMq.matches || nativeTimeline) return;
      const { default: Lenis } = await import("lenis");
      if (cancelled || reduceMq.matches) return;
      const lenis = new Lenis({ lerp, smoothWheel: true, syncTouch: false });
      instance = lenis;
      const loop = (now: number) => {
        if (document.hidden || reduceMq.matches) { teardown(); return; }
        lenis.raf(now);
        rafId = requestAnimationFrame(loop);
      };
      rafId = requestAnimationFrame(loop);
    };

    void boot();
    reduceMq.addEventListener("change", boot);
    fineMq.addEventListener("change", boot);
    return () => { cancelled = true; reduceMq.removeEventListener("change", boot); fineMq.removeEventListener("change", boot); teardown(); };
  }, [enableSmoothWheel, lerp]);
}
```

## 6. Spotlights and SVG draws

- **Card pointer spotlights.** Register `@property --sx` and `@property --sy` (`syntax: "<length>"; inherits: false`). Translate a radial gradient layer of size $2 \times \text{radius}$ via `translate3d(calc(var(--sx) - var(--radius)), calc(var(--sy) - var(--radius)), 0)`.
- **SVG architectural draws.** Set `pathLength="1"` directly on `<path>`, pair with `stroke-dasharray: 1` and `stroke-dashoffset: 1`, and transition `stroke-dashoffset: 0` without invoking `getTotalLength()`.
