# Physics, gesture runtime, and platform integration

Engineering reference for numerical spring integration, gesture velocity projection, React 19 concurrency, and platform shell constraints.

## 1. Fixed-timestep semi-implicit Euler solver (240Hz accumulator)

Clamp raw frame delta to `dt <= 0.032s` to protect against tab suspension spikes. Step physics in fixed `1 / 240` second (`4.167ms`) increments using a deterministic accumulator:

```ts
export class SpringSolver {
  private x = 0;
  private v = 0;
  private target = 0;
  private lastTime = 0;
  private accumulator = 0;
  private readonly STEP = 1 / 240;

  constructor(
    private readonly stiffness: number = 400,
    private readonly damping: number = 32,
    private readonly mass: number = 1,
  ) {}

  setTarget(target: number): void {
    this.target = target;
  }

  update(now: number): { x: number; settled: boolean } {
    if (!this.lastTime) this.lastTime = now;
    const dt = Math.min((now - this.lastTime) / 1000, 0.032);
    this.lastTime = now;
    this.accumulator += dt;

    while (this.accumulator >= this.STEP) {
      const force = -this.stiffness * (this.x - this.target);
      const dampingForce = -this.damping * this.v;
      const acceleration = (force + dampingForce) / this.mass;
      this.v += acceleration * this.STEP;
      this.x += this.v * this.STEP;
      this.accumulator -= this.STEP;
    }

    const settled = Math.abs(this.target - this.x) < 0.01 && Math.abs(this.v) < 0.01;
    if (settled) { this.x = this.target; this.v = 0; }
    return { x: this.x, settled };
  }
}
```

## 2. Gesture velocity projection and asymptotic rubber-banding

- **Rolling velocity buffer.** Sample pointer coordinates across a `40ms` rolling ring buffer. Zero accumulated velocity if the pointer idles for more than `45ms` before release.
- **Detent flick projection.** Predict carousel, sheet, or drawer snap targets using linear momentum:
  $$\text{projectedOffset} = \text{currentOffset} + \text{releaseVelocity} \times 0.12$$
  A brisk `1600px/s` flick over `25px` projects `192px` forward, cleanly advancing to the next snap detent.
- **Asymptotic rubber-banding.** When dragging past scroll or gesture boundaries by `overscroll` pixels across a container of dimension `dim`, compute damped displacement via:
  $$\text{damped} = \text{dim} \left(1 - \frac{1}{\frac{|\text{overscroll}| \cdot 0.55}{\text{dim}} + 1}\right)$$

## 3. Spring token calibration presets

| Preset Class | Stiffness ($k$) | Damping ($c$) | Mass ($m$) | Ratio ($\zeta$) | Recommended Targets |
|---|---|---|---|---|---|
| Critical snap | `420` | `41` | `1.0` | `1.00` | Segmented controls, toggles, tab bars |
| Tactile press | `400` | `32` | `1.0` | `0.80` | Push buttons, badge pops, spotlights |
| Overlay settle | `300` | `30` | `1.0` | `0.87` | Dialogs, drawers, FLIP layout morphs |
| Flick detent | `320` | `25` | `1.0` | `0.70` | Swipeable carousels, bottom sheet dismissals |

## 4. React 19 concurrency and SSR hydration parity (INV-06)

- **SSR DOM parity.** Render identical JSX structures across server rendering and client hydration. Never swap components conditionally based on client-only checks (`useReducedMotion()`); express reduced-motion overrides via CSS custom properties and `@media` queries.
- **Per-surface subscription registry.** Isolate rapid pointer coordinates or spring updates into dedicated refs and `useSyncExternalStore` selectors. Never broadcast high-frequency motion state through root React context.
- **Layer promotion budgeting.** Cap concurrent hardware-accelerated layers to at most 1 focal layer and 1 ambient layer per `100dvh` viewport fold. Excessive `will-change: transform` allocations risk GPU VRAM saturation (over `16MB` per layer on high-DPI displays).

## 5. Platform viewport, shell constraints, and Core Web Vitals

- **Core Web Vitals thresholds.** Keep motion strictly compositor-driven to honor performance budgets: `INP <= 200ms` (zero main-thread blocking loops), `LCP <= 2.5s` (frame-zero hero visibility without stagger delay), and `CLS <= 0.1` (static bounding containers and zero box-model layout tweens).
- **Mobile Safari viewport stability.** Use `100dvh` rather than `100vh` to account for dynamic address bar retraction.
- **Desktop native surfaces.** On macOS AppKit shells, mark non-interactive decorative headers with `-webkit-app-region: drag` while carving out interactive controls with `-webkit-app-region: no-drag`. On Windows Mica or Acrylic surfaces, keep background blur static (`<= 16px`) and avoid animating backdrop-filter inside moving layout hierarchies.
- **Vestibular accessibility bypass.** When `prefers-reduced-motion: reduce` is active, immediately cancel running `requestAnimationFrame` loops, unregister native scroll listeners, and snap state variables directly to final targets.
