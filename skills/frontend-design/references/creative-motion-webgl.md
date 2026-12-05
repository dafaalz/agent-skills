# Creative motion, WebGL, canvas effects, and GSAP choreography

Author hardware-composited visual choreography, GSAP ScrollTrigger scenes, WebGL/Three.js experiences, and creativity-gated canvas effects (`renderGlyphCanvas`), delegating UI spring solvers and state choreography strictly to `ui-motion`.

## 1. Visual choreography vs `ui-motion` delegation

- **When `ui-motion` owns the motion.** Delegate all UI spring physics (`stiffness`/`damping`), `motionStore` concurrency limits, hybrid pointer suppression, micro-distances (`4px`/`8px`/`30px`), route-level transitions, and tactile press choreography directly to `ui-motion`.
- **When CSS timing handles simple UI transitions.** Keep interactive state shifts brisk (`140ms-240ms`, smooth ease-out such as `cubic-bezier(0.22, 1, 0.36, 1)` or `--ease-out: cubic-bezier(0.16, 1, 0.3, 1)`, never `ease-in` on entrances or `transition: all`) restricted to `transform`, `opacity`, and `clip-path`, avoiding idle bobbing loops, with `--ease-in: cubic-bezier(0.7, 0, 0.84, 0)` for exits (~75% of enters), `--ease-in-out: cubic-bezier(0.65, 0, 0.35, 1)`, and standard buckets (`--dur-micro: 120ms`, `--dur-short: 220ms`, `--dur-long: 420ms`). Delay hover tooltips `800-1000ms` vs `0ms` focus; scale duration multiplier to `0x` on print/terminal static themes; always honor `@media (prefers-reduced-motion: reduce)`. Focus rings (`:focus-visible`) always appear at `0ms`.
- **Content-driven scroll moments and native-scroll guard.** Use cohesive, content-driven scroll moments where they advance the narrative (pinned stage stepping a live diagram or product view, or scroll-linked reveals via `animation-timeline` / `requestAnimationFrame`), sized cleanly for laptop and mobile screens. Keep scrolling strictly native and immediate on utility tools, news feeds, recipes, data views, and sidebar navigation menus. Cap staggered entrances under `500ms` total using `IntersectionObserver` (`animation-delay: calc(var(--i, 0) * 60ms)`); keep body prose and secondary sections still once revealed.

## 2. Smooth scroll, GSAP, and Three.js / WebGL lifecycles

Choose at most **one** smooth-scroll runtime (`Lenis` or `Locomotive Scroll`, never both) synced cleanly to `GSAP ScrollTrigger`. Follow progressive enhancement tiers strictly (`Tier A pure CSS @property/clip-path -> Tier B SVGOMG < 15KB hand SVG -> Tier C View Transitions / scroll-timeline / Motion / GSAP -> Tier D interactive WebGL -> Tier E/F generated or Lottie < 2MB last resort`):
- **Progressive browser APIs.** Guard `animation-timeline: scroll()/view()` inside `@supports (animation-timeline: view())`, use `document.startViewTransition()` cleanly when `prefers-reduced-motion` is off, cascade `WebGPU -> WebGL2 -> static poster`, virtualize `1000+` row lists (`TanStack Virtual` / `Virtuoso`), and offload heavy processing to `OffscreenCanvas` + Web Workers. When adding experimental Overdrive effects, propose 2 to 3 directions with browser/perf tradeoffs before writing code and inspect live frame smoothness.
- **Asset & SVG discipline.** Reject unprompted amorphous SVG illustration blobs, corporate-doodle humans, and Lottie replacements for simple CSS ticks/spinners. Permit deliberate Tier A CSS geometry and Tier B hand-authored SVGs (`<= 15KB` via SVGOMG), genuine portrait photos, and transparent PNG cutouts. Keep decorative characters split for animation inside an `aria-hidden="true"` wrapper alongside unsplit accessible DOM text.
- **WebGL / Three.js budgets & teardown.** Justify Three.js (`R3F` ~30KB or vanilla `three`, `glTF 2.0` + Draco, `KTX2` textures) strictly when 3D is genuinely interactive (never stationary rotating logos). Maintain `< 100` draw calls, `< 2MB` combined assets, `< 6s` load, capped DPR `<= 2`, `IntersectionObserver` + `Page Visibility API` offscreen pause, static poster fallback when WebGL2 is unavailable, and complete `dispose()` of geometries, materials, textures, render targets, and listeners on unmount. Disable smooth scroll and jump GSAP timelines immediately to final frames under `prefers-reduced-motion: reduce`.

## 3. Creativity-gated canvas effects (`Creativity >= 8` only)

Never apply pixel effects, dithering, or halftones to dashboards, settings panels, forms, tables, or utility UIs. Permit at most **one** focal hero canvas effect on high-concept editorial or brand showcases (`Creativity >= 8`):
- **Halftone Dot Grid & Dithering.** Sample static dot radius `light * (cell / 2)` or Ordered Bayer / Floyd-Steinberg error diffusion once into an off-screen buffer; zero continuous animation loops.
- **CSS/SVG Duotone.** Pair `grayscale` image filters with `mix-blend-mode: color`/`multiply` accent overlays or inline `<feColorMatrix>`.
- **Domain Glyph Canvas (`renderGlyphCanvas`).** Use domain-authentic glyphs (`$ % 1 7 4` finance; `. : / { } = #` code; `c d e g a ♭ ♯` audio; `. · : | + ▪` telemetry) at `6-10px` cells, `2-5%` cell jitter, `8-12 fps` ceiling (never 60fps), one-time `getImageData` initialization, offscreen glyph atlas caching, `IntersectionObserver` pausing, and static first-frame fallback on `prefers-reduced-motion: reduce`:

```js
export function renderGlyphCanvas(canvas, image, { cell = 8, chars = ". :/{}=#", font = "Geist Mono", fps = 8 } = {}) {
  const ctx = canvas.getContext("2d");
  const cols = Math.floor(canvas.width / cell);
  const rows = Math.floor(canvas.height / cell);
  const sampler = document.createElement("canvas");
  sampler.width = cols;
  sampler.height = rows;
  const sCtx = sampler.getContext("2d", { willReadFrequently: true });
  sCtx.drawImage(image, 0, 0, cols, rows);
  const pixels = sCtx.getImageData(0, 0, cols, rows).data;

  const atlas = document.createElement("canvas");
  atlas.width = cell * chars.length;
  atlas.height = cell;
  const aCtx = atlas.getContext("2d");
  aCtx.font = `500 ${cell + 1}px ${font}`;
  aCtx.textAlign = "center";
  aCtx.textBaseline = "middle";
  aCtx.fillStyle = "#ffffff";
  [...chars].forEach((c, idx) => aCtx.fillText(c, idx * cell + cell / 2, cell / 2));

  const cells = [];
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const i = (y * cols + x) * 4;
      const light = (0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]) / 255;
      cells.push({ x, y, light, seed: Math.random() });
    }
  }

  let frameId = 0;
  let lastTime = 0;
  let step = 0;
  let isVisible = true;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const observer = new IntersectionObserver(([entry]) => { isVisible = entry.isIntersecting; });
  observer.observe(canvas);

  const renderFrame = (animate) => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (const c of cells) {
      if (c.light < 0.06) continue;
      const jitter = animate && Math.sin(c.seed * 999 + step) > 0.94 ? 1 : 0;
      const idx = Math.min(chars.length - 1, Math.floor(c.light * chars.length) + jitter);
      ctx.drawImage(atlas, idx * cell, 0, cell, cell, c.x * cell, c.y * cell, cell, cell);
    }
  };

  renderFrame(false);
  if (reduced) {
    return () => observer.disconnect();
  }

  const loop = (now) => {
    frameId = requestAnimationFrame(loop);
    if (!isVisible || now - lastTime < 1000 / Math.min(fps, 12)) return;
    lastTime = now;
    renderFrame(true);
    step++;
  };
  frameId = requestAnimationFrame(loop);
  return () => {
    cancelAnimationFrame(frameId);
    observer.disconnect();
  };
}
```
