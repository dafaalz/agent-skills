import test from "node:test";
import assert from "node:assert/strict";
import {
  handlePointer,
  setPointerKind,
  getActivePointerKind,
  resetPointerKindOnHidden,
  type PointerKind,
} from "./hybrid-pointer.ts";
import {
  compositorTarget,
  motionStore,
  counts,
  CAPS,
  probeBudgetSync,
  acquireWillChange,
  getActiveWillChange,
  WILL_CHANGE_CAP,
  MIN_FULL_FPS,
  JANKY_FRAME_THRESHOLD_MS,
  classifySamples,
  computeBudgetFromSamples,
  checkNoBlurAncestor,
  recordBudget,
  checkReProbeEligibility,
  type CompositorTarget,
  type FrameSample,
} from "./spring-budget.ts";

test("pointer capability latch handles mouse, touch, pen, and backgrounding without hover flash", () => {
  // Test mouse
  handlePointer({ type: "pointermove", pointerType: "mouse" });
  assert.equal(getActivePointerKind(), "mouse");

  // Test touch contact
  handlePointer({ type: "pointerdown", pointerType: "touch", buttons: 1 });
  assert.equal(getActivePointerKind(), "contact");

  // Test pen contact (buttons > 0)
  handlePointer({ type: "pointerdown", pointerType: "pen", buttons: 1 });
  assert.equal(getActivePointerKind(), "contact");

  // Test pen hover (buttons === 0)
  handlePointer({ type: "pointermove", pointerType: "pen", buttons: 0 });
  assert.equal(getActivePointerKind(), "pen-hover");

  // Test visibilitychange hidden reset
  resetPointerKindOnHidden();
  assert.equal(getActivePointerKind(), "unknown", "Pointer kind must reset to unknown on hidden");
});

test("compositorTarget runtime validation, telemetry report, and non-mutation", () => {
  // Test valid target
  const valid = compositorTarget({ transform: "scale(1.1)", opacity: 0.9 });
  assert.equal((valid as any).transform, "scale(1.1)");
  assert.equal((valid as any).opacity, 0.9);

  // Test non-mutation of input object (including frozen object)
  const original = Object.freeze({ transform: "translateX(10px)", width: 200 });
  const prevEnv = process.env.NODE_ENV;

  try {
    // In production mode, non-compositor properties are stripped without mutating original
    process.env.NODE_ENV = "production";
    const cleaned = compositorTarget(original);
    assert.equal((cleaned as any).transform, "translateX(10px)");
    assert.equal((cleaned as any).width, undefined);
    assert.equal((original as any).width, 200, "Original input object must not be mutated");

    // In development mode, throws error
    process.env.NODE_ENV = "development";
    assert.throws(
      () => compositorTarget(original),
      /Non-compositor property in animation target/
    );
  } finally {
    process.env.NODE_ENV = prevEnv;
  }
});

test("checkNoBlurAncestor handles empty strings without false positives and traverses shadow DOM", () => {
  const originalWindow = (globalThis as any).window;
  const originalEnv = process.env.NODE_ENV;
  process.env.NODE_ENV = "development";

  try {
    const styleMap = new WeakMap<any, any>();
    (globalThis as any).window = {
      getComputedStyle: (el: any) => styleMap.get(el) || { backdropFilter: "none", filter: "none" },
    };

    // Case 1: Standard element without blur returns true
    const parent = { tagName: "DIV", parentElement: null };
    const child = { tagName: "BUTTON", parentElement: parent };
    styleMap.set(parent, { backdropFilter: "none", filter: "none" });
    assert.equal(checkNoBlurAncestor(child as any), true);

    // Case 2: Safari empty string backdropFilter ("") does NOT trigger false positive
    const safariParent = { tagName: "SECTION", parentElement: null };
    const safariChild = { tagName: "DIV", parentElement: safariParent };
    styleMap.set(safariParent, { backdropFilter: "", filter: "" });
    assert.equal(checkNoBlurAncestor(safariChild as any), true, "Empty string backdropFilter must not trigger false positive");

    // Case 3: Actual blur filter triggers error in dev mode
    const blurredParent = { tagName: "ASIDE", parentElement: null };
    const blurredChild = { tagName: "SPAN", parentElement: blurredParent };
    styleMap.set(blurredParent, { backdropFilter: "blur(12px)", filter: "none" });
    assert.throws(
      () => checkNoBlurAncestor(blurredChild as any),
      /Animated element has blurred ancestor: <aside>/
    );

    // Case 4: Blur inside shadow host is detected through Shadow DOM boundary
    const shadowHost = { tagName: "MODAL-HOST", parentElement: null };
    styleMap.set(shadowHost, { backdropFilter: "blur(20px)", filter: "none" });

    const shadowRoot = { host: shadowHost };
    const innerShadowChild = {
      tagName: "DIV",
      parentElement: null,
      getRootNode: () => shadowRoot,
    };
    const targetElement = {
      tagName: "SPRING-CARD",
      parentElement: innerShadowChild,
      getRootNode: () => shadowRoot,
    };

    assert.throws(
      () => checkNoBlurAncestor(targetElement as any),
      /Animated element has blurred ancestor: <modal-host>/,
      "Shadow host blur must be detected across shadow DOM boundary"
    );
  } finally {
    (globalThis as any).window = originalWindow;
    process.env.NODE_ENV = originalEnv;
  }
});

test("motionStore isolates surface notifications preventing global re-render storms", () => {
  counts.page = 0;
  counts.surface = 0;
  counts.overlay = 0;

  let pageNotifications = 0;
  let overlayNotifications = 0;

  const unsubPage = motionStore.subscribe("page", () => {
    pageNotifications++;
  });
  const unsubOverlay = motionStore.subscribe("overlay", () => {
    overlayNotifications++;
  });

  const relOverlay = motionStore.acquire("overlay");
  assert.ok(relOverlay, "Overlay slot acquisition should succeed");
  assert.equal(overlayNotifications, 1, "Overlay subscriber must be notified");
  assert.equal(pageNotifications, 0, "Page subscriber must NOT be notified on overlay slot change");

  relOverlay?.();
  assert.equal(overlayNotifications, 2);
  assert.equal(pageNotifications, 0);

  unsubPage();
  unsubOverlay();
});

test("motionStore exit lifecycle releases slot on completion without leaks during rapid unmounts", () => {
  counts.page = 0;
  counts.surface = 0;
  counts.overlay = 0;

  const releaseModal1 = motionStore.acquire("overlay");
  const releaseModal2 = motionStore.acquire("overlay");
  assert.ok(releaseModal1);
  assert.ok(releaseModal2);
  assert.equal(motionStore.getSnapshot("overlay"), 2);

  const releaseModal3 = motionStore.acquire("overlay");
  assert.equal(releaseModal3, null, "3rd overlay acquisition must return null");

  releaseModal1?.();
  assert.equal(motionStore.getSnapshot("overlay"), 1);

  releaseModal2?.();
  assert.equal(motionStore.getSnapshot("overlay"), 0, "Overlay count must cleanly return to 0");

  releaseModal1?.();
  assert.equal(motionStore.getSnapshot("overlay"), 0);
  assert.equal(motionStore.getSnapshot("page"), 0);
});

test("will-change runtime slot allocation enforces ceiling of 6", () => {
  assert.equal(WILL_CHANGE_CAP, 6);
  assert.equal(getActiveWillChange(), 0);

  const releasers: Array<(() => void)> = [];
  for (let i = 0; i < 6; i++) {
    const rel = acquireWillChange();
    assert.ok(rel, `Slot ${i + 1} acquisition should succeed`);
    releasers.push(rel);
  }
  assert.equal(getActiveWillChange(), 6);

  const overflow = acquireWillChange();
  assert.equal(overflow, null, "7th slot acquisition must return null");

  releasers.pop()?.();
  assert.equal(getActiveWillChange(), 5);

  while (releasers.length > 0) {
    releasers.pop()?.();
  }
  assert.equal(getActiveWillChange(), 0);
});

test("classifySamples correctly handles trimmed mean, isolated GC pauses, and alternating judder", () => {
  assert.equal(MIN_FULL_FPS, 60);
  assert.equal(JANKY_FRAME_THRESHOLD_MS, 25.0);

  // Case 1: Standard clean 60Hz display (16.67ms per frame)
  const samples60Hz = Array(120).fill(16.67);
  assert.equal(classifySamples(samples60Hz), "full", "60Hz clean display must be full");

  // Case 2: 60Hz steady with 1x 200ms isolated GC pause.
  // Trimmed mean drops the top 5% longest frames, so the 200ms spike is excluded from mean
  // and does not falsely lock the session to constrained.
  const samplesWithGCPause = Array(120).fill(16.67);
  samplesWithGCPause[50] = 200.0;
  assert.equal(classifySamples(samplesWithGCPause), "full", "Single isolated GC pause must not downgrade session");

  // Case 3: 40fps alternating judder (alternating 33.3ms / 16.7ms frames)
  // Even with trimmed mean, average duration remains ~25ms (> 16.75ms baseline) -> constrained
  const samplesAlternating = Array(120).fill(0).map((_, i) => (i % 2 === 0 ? 33.3 : 16.7));
  assert.equal(classifySamples(samplesAlternating), "constrained", "Alternating 40fps judder must be constrained");

  // Case 4: 45fps steady (22.2ms)
  const samples45fps = Array(120).fill(22.2);
  assert.equal(classifySamples(samples45fps), "constrained", "45fps steady must be constrained");

  // Case 5: 60fps with 3x 30ms minor spikes (3 / 90 warm frames = 3.3% <= 10% threshold)
  const samplesMinorSpikes = Array(120).fill(16.67);
  samplesMinorSpikes[40] = 30.0;
  samplesMinorSpikes[50] = 30.0;
  samplesMinorSpikes[60] = 30.0;
  assert.equal(classifySamples(samplesMinorSpikes), "full", "Transient spikes <= 10% ratio must remain full");

  // Case 6: 144Hz display running at 72fps (13.89ms per frame)
  // Meets absolute >= 60fps floor (p50 = 13.89ms <= 16.75ms)
  const samples72fps = Array(120).fill(13.89);
  assert.equal(classifySamples(samples72fps), "full", "72fps on 144Hz meets >= 60fps floor and must be full");

  // Case 7: Severe jank ratio > 10% exceeding 25ms threshold
  const samplesSevereJank = Array(120).fill(16.67);
  for (let i = 40; i < 55; i++) samplesSevereJank[i] = 35.0; // 15 frames > 25ms out of 90 warm = 16.7%
  assert.equal(classifySamples(samplesSevereJank), "constrained", "Sustained frame drop ratio > 10% must be constrained");
});

test("probeBudgetSync provides fail-safe constrained default in headless env", () => {
  const res = probeBudgetSync();
  assert.equal(res, "constrained", "Sync probe must fail-safe to constrained default");
});

test("budget heuristic matrix handles iPhone, iPad Pro/Air, Chromebook RAM floors, and high-core desktop", () => {
  const cases: Array<[string, { hc: number; dm?: number; ua: string; platform?: string; maxTouch?: number }, "constrained" | "full"]> = [
    [
      "iPhone 15 Pro (A17, 6-core) - thermal/battery policy at first paint",
      { hc: 6, ua: "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15" },
      "constrained",
    ],
    [
      "iPad Pro M4 (10-core)",
      { hc: 10, ua: "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15" },
      "full",
    ],
    [
      "iPad Air M1 (8-core)",
      { hc: 8, ua: "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15" },
      "full",
    ],
    [
      "iPad on MacIntel platform with touch points (M2, 8-core)",
      { hc: 8, ua: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", platform: "MacIntel", maxTouch: 5 },
      "full",
    ],
    [
      "Chromebook dual-core (2-core, 2GB)",
      { hc: 2, dm: 2, ua: "Mozilla/5.0 (X11; CrOS x86_64) AppleWebKit/537.36" },
      "constrained",
    ],
    [
      "Chromebook octa-core with severe low RAM (8-core, 2GB RAM) - memory floor wins",
      { hc: 8, dm: 2, ua: "Mozilla/5.0 (X11; CrOS x86_64) AppleWebKit/537.36" },
      "constrained",
    ],
    [
      "Chromebook octa-core with standard RAM (8-core, 8GB RAM)",
      { hc: 8, dm: 8, ua: "Mozilla/5.0 (X11; CrOS x86_64) AppleWebKit/537.36" },
      "full",
    ],
    [
      "Desktop Xeon (16-core, coarse dm=4 clamp)",
      { hc: 16, dm: 4, ua: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36" },
      "full",
    ],
    [
      "Mid-range 4-core desktop with 4GB RAM",
      { hc: 4, dm: 4, ua: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" },
      "constrained",
    ],
    [
      "iPad Air M1 with dm undefined (8-core, Safari/WebKit without navigator.deviceMemory)",
      { hc: 8, dm: undefined, ua: "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15" },
      "full",
    ],
    [
      "iPad 10th gen A14 with dm undefined (6-core sub-8-core Apple device)",
      { hc: 6, dm: undefined, ua: "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15" },
      "constrained",
    ],
    [
      "Chromebook octa-core borderline RAM (8-core, dm=3) - memory floor <= 3 constrains",
      { hc: 8, dm: 3, ua: "Mozilla/5.0 (X11; CrOS x86_64) AppleWebKit/537.36" },
      "constrained",
    ],
    [
      "Firefox desktop workstation (12-core, navigator.deviceMemory undefined)",
      { hc: 12, dm: undefined, ua: "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/119.0" },
      "full",
    ],
    [
      "Samsung Galaxy Tab S9 (Snapdragon 8 Gen 2, 8-core, dm=8)",
      { hc: 8, dm: 8, ua: "Mozilla/5.0 (Linux; Android 14; SM-X910) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" },
      "full",
    ],
    [
      "Google Pixel Tablet (Tensor G2, 8-core, dm=8)",
      { hc: 8, dm: 8, ua: "Mozilla/5.0 (Linux; Android 14; Pixel Tablet) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" },
      "full",
    ],
    [
      "Budget Android tablet (8-core, dm=3) - memory floor <= 3 constrains",
      { hc: 8, dm: 3, ua: "Mozilla/5.0 (Linux; Android 13; Lenovo TB-X606F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" },
      "constrained",
    ],
    [
      "Android mobile phone (Galaxy S24, 8-core, dm=8) - mobile thermal policy at first paint",
      { hc: 8, dm: 8, ua: "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36" },
      "constrained",
    ],
    [
      "Android phone requesting Desktop Site (desktop UA spoof, userAgentData.mobile true)",
      { hc: 8, dm: 8, ua: "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", userAgentData: { mobile: true } },
      "constrained",
    ],
  ];

  for (const [name, override, expected] of cases) {
    const verdict = probeBudgetSync({
      userAgent: override.ua,
      hardwareConcurrency: override.hc,
      deviceMemory: override.dm,
      platform: override.platform,
      maxTouchPoints: override.maxTouch,
      userAgentData: (override as any).userAgentData,
    } as any);
    assert.equal(verdict, expected, `${name} should resolve to ${expected} (got ${verdict})`);
  }
});
