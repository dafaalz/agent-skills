import { test, expect } from "@playwright/test";

test.describe("preset cascade layer resolution", () => {
  const presets = [
    "minimal",
    "origin",
    "enterprise",
    "glow",
    "ios",
    "brutalist",
    "neon-unknown",
  ];

  for (const preset of presets) {
    test(`preset ${preset} resolves deterministically via @layer`, async ({ page }: { page: any }) => {
      await page.goto("/skills/frontend-design/fixtures/theme-swap.html");
      await page.evaluate((p: string) => {
        document.documentElement.dataset.dsPreset = p;
      }, preset);

      const bg = await page.evaluate(() =>
        getComputedStyle(document.body).getPropertyValue("--agentfx-sem-bg").trim()
      );
      expect(bg).not.toBe("");
    });
  }
});

test.describe("subgrid track integrity", () => {
  test("track width preserved without auto-track collapse", async ({ page }: { page: any }) => {
    await page.goto("/skills/frontend-design/fixtures/subgrid-container.html");
    const before = await page.locator(".subgrid-row").evaluate((n: any) => n.getBoundingClientRect().width);
    await page.waitForTimeout(100);
    const after = await page.locator(".subgrid-row").evaluate((n: any) => n.getBoundingClientRect().width);
    expect(Math.abs(after - before)).toBeLessThan(0.5);
  });
});

test.describe("pointer latch event suppression", () => {
  test("touch suppresses hover; mouse clears suppression", async ({ page }: { page: any }) => {
    await page.goto("/skills/ui-motion/fixtures/hybrid-pointer.html");
    await page.dispatchEvent("body", "pointerdown", { pointerType: "touch", buttons: 1 });
    expect(await page.locator("html").getAttribute("data-hover-suppressed")).toBe("");

    await page.dispatchEvent("body", "pointermove", { pointerType: "mouse", buttons: 0 });
    expect(await page.locator("html").getAttribute("data-hover-suppressed")).toBeNull();
  });
});
