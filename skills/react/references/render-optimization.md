# Render and network optimization

Reference heuristics for reducing React re-renders, trimming HTTP payloads, improving Core Web Vitals, and measuring before and after performance deltas.

## React and framework optimization

* **React components.** Apply `React.memo`, `useMemo`, and `useCallback` only when profiling proves wasted re-renders and React Compiler is inactive (`compiler: false`). Virtualize long lists, split route chunks dynamically, avoid allocating inline handlers in hot render trees, and profile with React DevTools Profiler.
* **Effect stability and Portal ref timing.** Never reset interactive indices (`activeIndex`, highlighted row) inside a `useEffect` solely on a raw derived array reference (`filteredItems`), because inline parent arrays (`items={[...]}`) reset keyboard navigation on every parent re-render; derive a value signature key (`filteredKey`) or reset strictly when `open`, `query`, or the filtered item set changes. Never rely on a parent `useEffect` calling `document.getElementById` or reading ref arrays to call `scrollIntoView` inside a Radix or floating `Portal` mount; attach a memoized callback ref directly to the active child (`ref={isActive ? activeOptionRef : undefined}`) so scrolling runs deterministically right after the portaled node commits.
* **Framework-agnostic checks.** Co-locate state near leaf consumers, debounce high-frequency async triggers, cache pure derivations, and lazy-load secondary routes and panels.

## Network optimization

* **Request reduction.** Combine tiny static bundles, consolidate inline SVG icons into symbols or static modules, inline small critical assets, and prune unused third-party scripts.
* **API payload budgets.** Paginate collections instead of loading unbounded tables, fetch only fields rendered by the view, enable `gzip` or `brotli` compression, configure HTTP cache headers, and serve static assets through a CDN.
* **Slow-network resilience.** Adapt media quality to `navigator.connection`, apply reversible optimistic UI updates, prioritize visible route fetches, and preserve progressive enhancement fallbacks.

## Core Web Vitals thresholds

* **Largest Contentful Paint (`LCP < 2.5s`).** Compress and size hero media (`fetchpriority="high"`), inline critical CSS, preload fonts and hero assets, serve over CDN, and render primary shells on the server.
* **Interaction to Next Paint (`INP < 200ms`).** Yield long main-thread tasks, defer non-critical scripts, offload heavy CPU work to Web Workers, and reduce synchronous script work during user events.
* **Cumulative Layout Shift (`CLS < 0.1`).** Reserve explicit `width`/`height` or `aspect-ratio` dimensions on images, videos, embeds, and skeletons; never inject banners above already-painted content, and animate strictly `transform` and `opacity`.

```css
.image-container {
  aspect-ratio: 16 / 9;
}
```

## Performance measurement and verification

Measure on throttled mobile hardware and 3G/4G profiles rather than unthrottled desktop links using Chrome DevTools Performance and Lighthouse panels, WebPageTest, Chrome UX Report (CrUX), bundle analyzers, and real-user telemetry covering `LCP`, `INP` (which replaced `FID` in March 2024), `CLS`, `TTI`, `FCP`, `TBT`, bundle bytes, and network request counts.

* **Before and after deltas.** Compare median Lighthouse, bundle size, and real-user telemetry against `$REACT_RUN_DIR/baseline.json`.
* **Cross-device matrix.** Verify responsiveness on low-end mobile devices under throttled network conditions without functional or accessibility regressions.
* **Invariants to preserve.** Never optimize blindly without baseline measurements, never strip accessibility attributes or semantic markup for render savings, and avoid spreading permanent `will-change` across large DOM subtrees.

Once runtime metrics pass verification, hand off visual polish or contrast and focus verification to `frontend-design` and `ui-ux-review`.
