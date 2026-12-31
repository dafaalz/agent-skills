/**
 * WebKit Smoke Test Runner using native safaridriver WebDriver REST API.
 * Requires zero npm dependencies (uses native fetch in Node 18+).
 *
 * Setup Instructions (choose one to enable Safari Remote Automation):
 *
 * Path A (terminal, requires sudo):
 *   sudo safaridriver --enable
 *
 * Path B (macOS GUI, NO sudo required — preferred):
 *   1. Open Safari -> Settings (Cmd + ,) -> Advanced
 *   2. Check "Show features for web developers" (or "Show Develop menu in menu bar")
 *   3. In Safari menu bar -> Developer tab -> check "Allow Remote Automation"
 *
 * After enabling (Path A or Path B), start safaridriver daemon (no sudo):
 *   safaridriver --port 4444 &
 *
 * Then run this script:
 *   node scripts/webkit-smoke.mjs
 */

const DRIVER_URL = "http://127.0.0.1:4444";
const FIXTURE_BASE = "http://localhost:8088";

async function executeScript(sessionId, script, args = []) {
  const res = await fetch(`${DRIVER_URL}/session/${sessionId}/execute/sync`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ script, args }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data?.value?.error) {
    throw new Error(`WebDriver executeScript failed (${res.status}): ${data?.value?.message || data?.value?.error || res.statusText}`);
  }
  return data.value;
}

async function navigate(sessionId, url) {
  const res = await fetch(`${DRIVER_URL}/session/${sessionId}/url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data?.value?.error) {
    throw new Error(`WebDriver navigate(${url}) failed (${res.status}): ${data?.value?.message || data?.value?.error || res.statusText}`);
  }
}

async function run() {
  console.log("Connecting to safaridriver at", DRIVER_URL, "...");

  let sessionRes;
  try {
    sessionRes = await fetch(`${DRIVER_URL}/session`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        capabilities: {
          alwaysMatch: { browserName: "safari" },
        },
      }),
    });
  } catch (err) {
    console.error("Failed to connect to safaridriver at port 4444.");
    console.error("Please ensure safaridriver is running: 'safaridriver --port 4444 &'");
    process.exit(1);
  }

  const sessionData = await sessionRes.json();
  const sessionId = sessionData.value?.sessionId || sessionData.sessionId;
  if (!sessionId) {
    console.error("Failed to acquire session from safaridriver:", sessionData);
    process.exit(1);
  }
  console.log("Acquired WebKit session:", sessionId);

  try {
    // 1. Test Theme Swap: enterprise preset differs from base, while minimal equals base fallback
    console.log("Checking theme-swap in WebKit...");
    await navigate(sessionId, `${FIXTURE_BASE}/skills/frontend-design/fixtures/theme-swap.html`);

    const themeCheck = await executeScript(sessionId, `
      const root = document.documentElement;
      const getBg = (preset) => {
        root.dataset.dsPreset = preset;
        return getComputedStyle(document.body).backgroundColor;
      };
      const minimalBg = getBg("minimal");
      const enterpriseBg = getBg("enterprise");
      const fallbackBg = getBg("neon-unknown");

      return {
        minimalBg,
        enterpriseBg,
        fallbackBg,
        minimalMatchesFallback: minimalBg === fallbackBg,
        enterpriseDistinctFromMinimal: enterpriseBg !== minimalBg,
        nonEmpty: Boolean(minimalBg) && minimalBg !== "rgba(0, 0, 0, 0)" && minimalBg !== "transparent",
      };
    `);

    console.log("WebKit theme check:", themeCheck);
    if (!themeCheck.nonEmpty) {
      throw new Error(`FAIL: minimalBg resolved to empty or transparent: "${themeCheck.minimalBg}"`);
    }
    if (!themeCheck.minimalMatchesFallback) {
      throw new Error(`FAIL: Minimal (${themeCheck.minimalBg}) and Fallback (${themeCheck.fallbackBg}) do not match in WebKit`);
    }
    if (!themeCheck.enterpriseDistinctFromMinimal) {
      throw new Error(`FAIL: Enterprise (${themeCheck.enterpriseBg}) equals Minimal (${themeCheck.minimalBg}) — @layer ds-preset not applied in WebKit`);
    }
    console.log(`PASS: WebKit @layer ds-preset resolves enterprise (${themeCheck.enterpriseBg}) distinct from base/minimal (${themeCheck.minimalBg})`);

    // 2. Test Subgrid Containment: verify WebKit drops contain: style on Path A & Path B inner content
    console.log("Checking subgrid containment in WebKit...");
    await navigate(sessionId, `${FIXTURE_BASE}/skills/frontend-design/fixtures/subgrid-container.html`);

    const containCheck = await executeScript(sessionId, `
      const cellA = document.querySelector(".cell-wrapper-path-a");
      const cellB = document.querySelector(".cell-wrapper-path-b");
      const cellBContent = document.querySelector(".cell-wrapper-path-b .cell-content");
      const csA = getComputedStyle(cellA);
      const csB = getComputedStyle(cellB);
      const csBContent = cellBContent ? getComputedStyle(cellBContent) : null;
      const supportsStyle = CSS.supports("contain", "style");
      return {
        pathAContain: csA.contain || "none",
        pathBContain: csB.contain || "none",
        pathBContentContain: csBContent ? (csBContent.contain || "none") : "missing",
        supportsStyle,
      };
    `);

    console.log("WebKit containment check:", containCheck);

    // Cross-check CSS.supports("contain", "style") with computed styles
    if (!containCheck.supportsStyle) {
      // Expected Safari behavior: contain: style is unsupported
      if (containCheck.pathAContain !== "layout") {
        throw new Error(`FAIL: Expected Path A contain to drop "style" to "layout", got "${containCheck.pathAContain}"`);
      }
      if (containCheck.pathBContentContain !== "none") {
        throw new Error(`FAIL: Expected Path B inner content contain to drop unsupported "style" to "none", got "${containCheck.pathBContentContain}"`);
      }
      console.log("PASS: CSS.supports matches getComputedStyle: contain: style is unsupported and safely dropped");
    } else {
      // Behavior change: Safari gained contain: style support
      if (containCheck.pathAContain !== "layout style" || containCheck.pathBContentContain !== "style") {
        throw new Error(`FAIL: CSS.supports reported true but computed styles diverged: Path A=${containCheck.pathAContain}, Path B Content=${containCheck.pathBContentContain}`);
      }
      console.log("NOTE: Safari supports contain: style; computed styles honor style containment");
    }

    // Path B wrapper must NEVER acquire layout containment
    if (containCheck.pathBContain.includes("layout")) {
      throw new Error(`FAIL: Path B wrapper unexpectedly acquired layout containment in WebKit: "${containCheck.pathBContain}"`);
    }
    console.log("PASS: Path B wrapper remains free of layout containment:", containCheck.pathBContain);

    // 3. Test Unlayered Host Collision Preflight in WebKit
    console.log("Checking unlayered host collision preflight in WebKit...");
    await navigate(sessionId, `${FIXTURE_BASE}/skills/frontend-design/fixtures/theme-swap-unlayered-host.html`);

    const collisionCheck = await executeScript(sessionId, `
      const collisions = typeof window.detectCollisions === "function" ? window.detectCollisions() : [];
      const bodyBg = getComputedStyle(document.body).backgroundColor;
      return { collisions, bodyBg };
    `);

    console.log("WebKit unlayered host preflight check:", collisionCheck);
    if (!Array.isArray(collisionCheck.collisions) || collisionCheck.collisions.length === 0) {
      throw new Error(`FAIL: Preflight scanner failed to detect unlayered collision in WebKit: ${JSON.stringify(collisionCheck.collisions)}`);
    }
    console.log("PASS: WebKit detected unlayered host collision correctly:", collisionCheck.collisions);

    console.log("All WebKit smoke assertions passed successfully!");
  } finally {
    await fetch(`${DRIVER_URL}/session/${sessionId}`, { method: "DELETE" });
    console.log("WebKit session released.");
  }
}

run().catch((err) => {
  console.error("WebKit smoke run error:", err);
  process.exit(1);
});
