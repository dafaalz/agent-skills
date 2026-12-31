const isProdEnv = () =>
    typeof process !== "undefined" && Boolean(process.env && process.env.NODE_ENV === "production");

export function compositorTarget(v) {
    const invalidKeys = Object.keys(v).filter((k) => k !== "transform" && k !== "opacity");
    if (invalidKeys.length === 0) {
        return v;
    }
    for (const k of invalidKeys) {
        if (typeof reportError === "function") {
            try {
                reportError(new Error(`Non-compositor property in animation target: "${k}". Springs restricted to transform/opacity.`));
            }
            catch { }
        }
    }
    if (!isProdEnv()) {
        throw new Error(`Non-compositor property in animation target: "${invalidKeys[0]}". Springs restricted to transform/opacity.`);
    }
    const out = {};
    if (Object.prototype.hasOwnProperty.call(v, "transform")) out.transform = v.transform;
    if (Object.prototype.hasOwnProperty.call(v, "opacity")) out.opacity = v.opacity;
    return out;
}
/**
 * Runtime check preventing spring animation inside blurred ancestors.
 * Traverses parentElement tree checking for backdrop-filter or filter: blur().
 */
export function checkNoBlurAncestor(el) {
    let n = el?.parentElement ?? null;
    while (n) {
        if (typeof window !== "undefined" && typeof window.getComputedStyle === "function") {
            const cs = window.getComputedStyle(n);
            const bf = cs.backdropFilter || cs.webkitBackdropFilter || "";
            const f = cs.filter || "";
            if ((bf && bf !== "none") || f.includes("blur")) {
                if (typeof reportError === "function") {
                    try {
                        reportError(new Error(`Animated element has blurred ancestor: <${n.tagName.toLowerCase()}>`));
                    }
                    catch { }
                }
                if (!isProdEnv()) {
                    throw new Error(`Animated element has blurred ancestor: <${n.tagName.toLowerCase()}>`);
                }
                return false;
            }
        }
        n = n.parentElement;
    }
    return true;
}
export const CAPS = {
    page: 12,
    surface: 4,
    overlay: 2,
};
export const counts = {
    page: 0,
    surface: 0,
    overlay: 0,
};
const perSurface = new Map();
function notifySurface(s) {
    perSurface.get(s)?.forEach((fn) => fn());
}
export const motionStore = {
    subscribe(surface, callback) {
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
    getSnapshot(s) {
        return counts[s];
    },
    getServerSnapshot() {
        return 0;
    },
    acquire(s) {
        if (counts[s] >= CAPS[s] || (s !== "page" && counts.page >= CAPS.page)) {
            return null;
        }
        counts[s]++;
        if (s !== "page")
            counts.page++;
        notifySurface(s);
        let done = false;
        return () => {
            if (!done) {
                done = true;
                counts[s]--;
                if (s !== "page")
                    counts.page--;
                notifySurface(s);
            }
        };
    },
};
/**
 * Runtime will-change slot allocation with strict viewport ceiling (<= 6).
 * Note: Framer Motion automatically injects will-change: transform during active runs.
 * acquireWillChange() bounds application-level explicit hints; Framer Motion internal promotions
 * run independently unless overridden via style={{ willChange: "auto" }}.
 */
let activeWillChange = 0;
export const WILL_CHANGE_CAP = 6;
export function getActiveWillChange() {
    return activeWillChange;
}
export function acquireWillChange() {
    if (activeWillChange >= WILL_CHANGE_CAP)
        return null;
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
/**
 * Synchronous fail-safe and adaptive budget probes.
 */
export function probeBudgetSync() {
    if (typeof window === "undefined")
        return "constrained";
    // Display capability signals (e-ink, slow refreshing displays, reduced motion)
    // (update: slow) is a display capability signal, not a compute load signal
    if (typeof window.matchMedia === "function") {
        if (window.matchMedia("(prefers-reduced-motion: reduce)").matches)
            return "constrained";
        if (window.matchMedia("(update: slow)").matches)
            return "constrained";
    }
    // Device compute load and memory signals
    const nav = typeof navigator !== "undefined" ? navigator : null;
    if (nav) {
        const ua = nav.userAgent || "";
        const isIPad = /iPad/.test(ua) ||
            (nav.platform === "MacIntel" && nav.maxTouchPoints > 1);
        const isPhone = /iPhone|iPod/.test(ua);
        // Phones default to constrained to protect battery and thermals
        if (isPhone)
            return "constrained";
        // iPad Pro M-series typically reports hardwareConcurrency >= 8; starts full
        if (isIPad) {
            const hc = nav.hardwareConcurrency ?? 0;
            return hc >= 8 ? "full" : "constrained";
        }
        const dm = nav.deviceMemory;
        if (typeof dm === "number" && dm <= 4)
            return "constrained";
        const hc = nav.hardwareConcurrency ?? 0;
        if (hc > 0 && hc <= 4)
            return "constrained";
        if (hc >= 8)
            return "full";
    }
    // Fail-safe default: constrained, refinable via runtime sampling
    return "constrained";
}
export const JANKY_MULTIPLIER = 2.5;
/**
 * Compute budget classification from raw frame duration samples.
 * Clamps nominal between 8.3ms (120Hz) and 16.7ms (60Hz) to prevent lenient
 * thresholds on slow-but-steady devices (e.g. steady 45fps / 22ms).
 */
export function computeBudgetFromSamples(samples) {
    if (samples.length === 0)
        return "constrained";
    const warm = samples.slice(Math.min(30, Math.floor(samples.length * 0.25))).sort((a, b) => a - b);
    if (warm.length === 0)
        return "constrained";
    const p10 = warm[Math.floor(warm.length * 0.1)] ?? 16.7;
    const p50 = warm[Math.floor(warm.length * 0.5)] ?? 16.7;
    // nominal refresh: never assume faster than 8.3ms (120Hz) and never assume
    // slower than 16.7ms (60Hz) for jank threshold purposes.
    // Use p10 as the fast-frame anchor, but cap to 16.7ms so slow-steady sessions do not get a lenient threshold.
    const nominal = Math.max(8.3, Math.min(16.7, p10));
    const threshold = nominal * JANKY_MULTIPLIER; // 20.8ms on 120Hz, 41.7ms on 60Hz
    // Slow-but-steady detection: if median frame duration exceeds 60Hz by >20% (e.g. 45fps/22ms), downgrade
    const slowSteady = p50 > 16.7 * 1.2;
    // Jank detection: fraction of frames exceeding threshold
    const jankyCount = warm.filter((d) => d > threshold).length;
    const jankyRatio = jankyCount / warm.length;
    return slowSteady || jankyRatio > 0.1 ? "constrained" : "full";
}
let constrainedSince = 0;
export function recordBudget(b) {
    if (b === "constrained" && constrainedSince === 0) {
        constrainedSince = typeof performance !== "undefined" ? performance.now() : Date.now();
    }
    else if (b === "full") {
        constrainedSince = 0;
    }
    if (typeof document !== "undefined") {
        document.documentElement.dataset.motionBudget = b;
    }
}
export function checkReProbeEligibility() {
    if (constrainedSince > 0 && typeof performance !== "undefined") {
        return performance.now() - constrainedSince > 30000;
    }
    return false;
}
export async function refineBudget() {
    if (typeof window === "undefined")
        return "constrained";
    const samples = [];
    let prev = performance.now();
    await new Promise((res) => {
        let n = 0;
        const tick = (t) => {
            if (n++ > 0)
                samples.push(t - prev);
            prev = t;
            if (n < 120)
                requestAnimationFrame(tick);
            else
                res();
        };
        requestAnimationFrame(tick);
    });
    const budget = computeBudgetFromSamples(samples);
    recordBudget(budget);
    return budget;
}
/**
 * Schedule budget refinement based on elapsed time after interaction, not idle callbacks.
 * Ensures busy or constrained devices are evaluated within MAX_WAIT_MS (8000ms).
 */
export function scheduleRefineBudget() {
    if (typeof window === "undefined")
        return;
    const start = performance.now();
    const MIN_DELAY_MS = 3000;
    const MAX_WAIT_MS = 8000;
    const tick = () => {
        const elapsed = performance.now() - start;
        if (elapsed < MIN_DELAY_MS) {
            setTimeout(tick, 250);
            return;
        }
        void refineBudget();
    };
    setTimeout(tick, MIN_DELAY_MS);
    setTimeout(() => void refineBudget(), MAX_WAIT_MS);
}
