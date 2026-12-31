/**
 * Compositor property brand type and non-mutating runtime validator.
 * Brand boundaries reduce accidental bypass by requiring construction through compositorTarget.
 * Deliberate "as unknown as CompositorTarget" casts remain possible in TypeScript; review for them in code review.
 * reportError in production provides runtime telemetry if unstripped non-compositor properties pass through.
 */
declare const CompositorBrand: unique symbol;

export type CompositorTarget = {
  readonly [CompositorBrand]: true;
  transform?: string | string[];
  opacity?: number;
};

// Declaring reportError for runtime telemetry when available
declare function reportError(err: any): void;

const isProdEnv = (): boolean =>
  typeof process !== "undefined" && Boolean(process.env && process.env.NODE_ENV === "production");

export function compositorTarget<T extends Record<string, unknown>>(v: T): CompositorTarget {
  const invalidKeys = Object.keys(v).filter((k) => k !== "transform" && k !== "opacity");
  if (invalidKeys.length === 0) {
    return v as unknown as CompositorTarget;
  }
  for (const k of invalidKeys) {
    if (typeof reportError === "function") {
      try {
        reportError(new Error(`Non-compositor property in animation target: "${k}". Springs restricted to transform/opacity.`));
      } catch {}
    }
  }
  if (!isProdEnv()) {
    throw new Error(`Non-compositor property in animation target: "${invalidKeys[0]}". Springs restricted to transform/opacity.`);
  }
  const out: Record<string, unknown> = {};
  if (Object.prototype.hasOwnProperty.call(v, "transform")) out.transform = v.transform;
  if (Object.prototype.hasOwnProperty.call(v, "opacity")) out.opacity = v.opacity;
  return out as unknown as CompositorTarget;
}

/**
 * Checks whether an element has a blur filter or backdrop-filter applied.
 * Avoids false positives on empty string "" in Safari or older engines.
 */
function hasBlur(el: Element): boolean {
  if (typeof window === "undefined" || typeof window.getComputedStyle !== "function") return false;
  const cs = window.getComputedStyle(el);
  const bf = cs.backdropFilter || (cs as any).webkitBackdropFilter || "";
  const f = cs.filter || "";
  return (bf !== "" && bf !== "none") || (f !== "" && f.includes("blur"));
}

/**
 * Runtime check preventing spring animation inside blurred ancestors.
 * Traverses element hierarchy crossing Shadow DOM boundaries via shadow root host.
 */
export function checkNoBlurAncestor(el: HTMLElement | null): boolean {
  let n: Element | null = el?.parentElement ?? null;
  while (n) {
    if (hasBlur(n)) {
      const err = new Error(`Animated element has blurred ancestor: <${n.tagName.toLowerCase()}>`);
      if (typeof reportError === "function") {
        try { reportError(err); } catch {}
      }
      if (process.env.NODE_ENV !== "production") {
        throw err;
      }
      return false;
    }
    // Cross Shadow DOM boundary if node is child of a shadow root
    const rootNode = typeof (n as any).getRootNode === "function" ? (n as any).getRootNode() : null;
    const shadowHost = (rootNode && (rootNode as ShadowRoot).host) ? (rootNode as ShadowRoot).host : null;
    n = n.parentElement ?? (shadowHost as Element) ?? null;
  }
  return true;
}

/**
 * Unified multi-surface motion store with per-surface subscription registry.
 * Eliminates global re-render storms across unaffected surfaces.
 */
export type Surface = "page" | "surface" | "overlay";

export const CAPS: Record<Surface, number> = {
  page: 12,
  surface: 4,
  overlay: 2,
};

export const counts: Record<Surface, number> = {
  page: 0,
  surface: 0,
  overlay: 0,
};

const perSurface = new Map<Surface, Set<() => void>>();

function notifySurface(s: Surface) {
  perSurface.get(s)?.forEach((fn) => fn());
}

export const motionStore = {
  subscribe(surface: Surface, callback: () => void) {
    let set = perSurface.get(surface);
    if (!set) {
      set = new Set();
      perSurface.set(surface, set);
    }
    set.add(callback);
    return () => {
      set?.delete(callback);
    };
  },
  getSnapshot(s: Surface): number {
    return counts[s];
  },
  getServerSnapshot(): number {
    return 0;
  },
  acquire(s: Surface): (() => void) | null {
    if (counts[s] >= CAPS[s] || (s !== "page" && counts.page >= CAPS.page)) {
      return null;
    }
    counts[s]++;
    if (s !== "page") counts.page++;
    notifySurface(s);

    let done = false;
    return () => {
      if (!done) {
        done = true;
        counts[s]--;
        if (s !== "page") counts.page--;
        notifySurface(s);
      }
    };
  },
};

/**
 * Runtime will-change slot allocation with strict viewport ceiling (<= 6).
 * Bounds explicit application-level will-change hints across the viewport.
 */
let activeWillChange = 0;
export const WILL_CHANGE_CAP = 6;

export function getActiveWillChange(): number {
  return activeWillChange;
}

export function acquireWillChange(): (() => void) | null {
  if (activeWillChange >= WILL_CHANGE_CAP) return null;
  activeWillChange++;
  if (typeof document !== "undefined") {
    document.documentElement.dataset.willChangeCount = String(activeWillChange);
  }
  let released = false;
  return () => {
    if (!released) {
      released = true;
      activeWillChange--;
      if (typeof document !== "undefined") {
        document.documentElement.dataset.willChangeCount = String(activeWillChange);
      }
    }
  };
}

export type NavigatorSignalOverride = {
  userAgent?: string;
  platform?: string;
  maxTouchPoints?: number;
  hardwareConcurrency?: number;
  deviceMemory?: number;
};

/**
 * Synchronous fail-safe and adaptive budget probes.
 */
export function probeBudgetSync(navOverride?: NavigatorSignalOverride): "constrained" | "full" {
  if (typeof window === "undefined" && !navOverride) return "constrained";

  // Display capability signals (e-ink, slow refreshing displays, reduced motion)
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return "constrained";
    if (window.matchMedia("(update: slow)").matches) return "constrained";
  }

  // Device compute load and memory signals
  const nav = navOverride || (typeof navigator !== "undefined" ? navigator : null);
  if (nav) {
    const ua = nav.userAgent || "";
    const isIPad =
      /iPad/.test(ua) ||
      (nav.platform === "MacIntel" && ((nav as any).maxTouchPoints ?? 0) > 1);
    const uadMobile = Boolean((nav as any).userAgentData?.mobile);
    const isPhone = /iPhone|iPod/.test(ua) || (/Android/.test(ua) && /Mobile/.test(ua)) || uadMobile;

    // Phones default to constrained at initial paint as a deliberate thermal and battery preservation
    // policy (not a hardware capability ceiling). Refinement via refineBudget() upgrades capable devices
    // (such as iPhone 15 Pro, Galaxy S24) after 3-8 seconds if frame throughput is sustained.
    if (isPhone) return "constrained";

    // iPad Pro / Air M-series typically reports hardwareConcurrency >= 8
    if (isIPad) {
      const hc = nav.hardwareConcurrency ?? 0;
      return hc >= 8 ? "full" : "constrained";
    }

    const dm = (nav as { deviceMemory?: number }).deviceMemory;
    const hc = nav.hardwareConcurrency ?? 0;

    // Strict memory floor: severe memory pressure (<= 3 GB RAM, e.g. budget Chromebook / low-end laptop)
    // constrains budget regardless of CPU core count to prevent OOM tab crashes and GC frame stalls.
    if (typeof dm === "number" && dm <= 3) return "constrained";

    // Coarse deviceMemory clamp (dm = 4): on workstations/laptops with hc >= 8, high CPU capacity
    // overrides Chrome's 4GB deviceMemory reporting clamp. For lower core counts (hc <= 4), dm <= 4 constrains.
    if (typeof dm === "number" && dm <= 4 && hc <= 4) return "constrained";

    if (hc > 0 && hc <= 4) return "constrained";
    if (hc >= 8) return "full";
  }

  // Fail-safe default: constrained, refinable via runtime sampling
  return "constrained";
}

export const MIN_FULL_FPS = 60; // Explicit throughput contract: full budget mandates >= 60fps throughput
export const JANKY_FRAME_THRESHOLD_MS = 25.0; // Uniform threshold aligned with absolute 60fps floor

export type FrameSample = { t: number; d: number };

/**
 * Pure classification function operating on timestamped or duration samples.
 *
 * Overlapping Guard Policy:
 * "full" requires both:
 * (a) Throughput floor: p50 <= 16.75ms AND trimmedMean <= 16.75ms (sustained >= 60fps throughput)
 * (b) Jank ceiling: <= 10% of warm frames exceed 25.0ms (momentary drops below 40fps)
 *
 * Interplay and Binding Constraints:
 * Trimmed mean drops the top 5% of longest frames (4 frames out of 90 warm frames).
 * For 30ms spikes:
 * - 4 frames at 30ms: top 5% trim drops all 4 -> trimmedMean remains ~16.7ms -> "full"
 * - 5 frames at 30ms: top 5% trim drops 4, leaving 1x 30ms frame in mean -> trimmedMean ~16.85ms -> "constrained"
 * Thus, (a) trimmedMean is the binding constraint for >= 30ms spikes (acting at ~5-6 frames / 5.5%),
 * while (b) the 10% janky ceiling acts as a hard backstop catching sustained 25-30ms judder.
 */
export function classifySamples(samples: FrameSample[] | number[]): "constrained" | "full" {
  if (samples.length === 0) return "constrained";

  const durations: number[] = typeof samples[0] === "number"
    ? (samples as number[])
    : (samples as FrameSample[]).map((s) => s.d);

  // Skip cold startup frames (first 30 frames or 25% of sample set)
  const warm = durations.slice(Math.min(30, Math.floor(durations.length * 0.25))).sort((a, b) => a - b);
  if (warm.length === 0) return "constrained";

  const p50 = warm[Math.floor(warm.length * 0.5)] ?? 16.7;

  // Trimmed mean: drop top 5% longest frames to guard against isolated GC pauses or tab switch blips
  const trimCount = Math.max(1, Math.floor(warm.length * 0.05));
  const trimmed = warm.slice(0, warm.length - trimCount);
  const trimmedMean = trimmed.reduce((acc, v) => acc + v, 0) / trimmed.length;

  // Absolute floor rule: throughput must sustain >= 60fps
  const isSlow = p50 > 16.75 || trimmedMean > 16.75;

  // Jank detection: fraction of warm frames exceeding the 25.0ms threshold
  const jankyCount = warm.filter((d) => d > JANKY_FRAME_THRESHOLD_MS).length;
  const jankyRatio = jankyCount / warm.length;

  return isSlow || jankyRatio > 0.1 ? "constrained" : "full";
}

// Backward compatibility alias
export const computeBudgetFromSamples = classifySamples;

let constrainedSince = 0;

export function recordBudget(b: "constrained" | "full"): void {
  if (b === "constrained" && constrainedSince === 0) {
    constrainedSince = typeof performance !== "undefined" ? performance.now() : Date.now();
  } else if (b === "full") {
    constrainedSince = 0;
  }
  if (typeof document !== "undefined") {
    document.documentElement.dataset.motionBudget = b;
  }
}

export function checkReProbeEligibility(): boolean {
  if (constrainedSince > 0 && typeof performance !== "undefined") {
    return performance.now() - constrainedSince > 30000;
  }
  return false;
}

/**
 * Production path: samples 120 real requestAnimationFrame intervals.
 */
export async function refineBudget(): Promise<"constrained" | "full"> {
  if (typeof window === "undefined") return "constrained";
  const samples: FrameSample[] = [];
  let prev = performance.now();

  await new Promise<void>((res) => {
    let n = 0;
    const tick = (t: number) => {
      if (n++ > 0) samples.push({ t, d: t - prev });
      prev = t;
      if (n < 120) requestAnimationFrame(tick);
      else res();
    };
    requestAnimationFrame(tick);
  });

  const budget = classifySamples(samples);
  if (budget === "full") {
    longTaskStreak = 0;
    lastLongTaskAt = 0;
  }
  recordBudget(budget);
  return budget;
}

export const LONG_TASK_THRESHOLD_MS = 120;
let longTaskStreak = 0;
let lastLongTaskAt = 0;

/**
 * Resets long-task streak tracking.
 */
export function resetLongTaskStreak(): void {
  longTaskStreak = 0;
  lastLongTaskAt = 0;
}

/**
 * Schedules budget refinement using scheduler.postTask where available.
 * Attaches a PerformanceObserver for sustained long tasks (> 120ms) or long tasks occurring
 * during active motion (motionStore in flight) to detect thread lockups without false-positive
 * latching from isolated JSON parsing or hydration blips. Uses a 30s sliding window.
 */
export function scheduleRefineBudget(): void {
  if (typeof window === "undefined") return;
  const MIN_DELAY_MS = 3000;
  const MAX_WAIT_MS = 8000;

  if (typeof window.PerformanceObserver === "function") {
    try {
      const po = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (entry.duration > LONG_TASK_THRESHOLD_MS) {
            const now = typeof performance !== "undefined" ? performance.now() : Date.now();
            // Reset streak if no long task occurred within the 30s re-probe window
            if (now - lastLongTaskAt > 30_000) {
              longTaskStreak = 0;
            }
            lastLongTaskAt = now;
            longTaskStreak++;

            const hasActiveMotion = (counts.page + counts.surface + counts.overlay) > 0;
            if (hasActiveMotion || longTaskStreak >= 2) {
              recordBudget("constrained");
            }
          }
        }
      });
      po.observe({ entryTypes: ["longtask"] });
    } catch {
      // entryTypes: ["longtask"] unsupported or restricted
    }
  }

  let refined = false;
  let fallbackTimer: ReturnType<typeof setTimeout> | null = null;
  const runRefineOnce = () => {
    if (refined) return;
    refined = true;
    if (fallbackTimer !== null) {
      clearTimeout(fallbackTimer);
      fallbackTimer = null;
    }
    void refineBudget();
  };

  const post = (typeof (window as any).scheduler !== "undefined" && typeof (window as any).scheduler.postTask === "function")
    ? (cb: () => void) => (window as any).scheduler.postTask(cb, { priority: "background", delay: MIN_DELAY_MS })
    : (cb: () => void) => setTimeout(cb, MIN_DELAY_MS);

  post(runRefineOnce);
  fallbackTimer = setTimeout(runRefineOnce, MAX_WAIT_MS);
}
