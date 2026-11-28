import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

test("theme-swap.css guarantees cascade layer precedence and unknown preset fallback", () => {
  const cssPath = path.join(__dirname, "theme-swap.css");
  const cssContent = fs.readFileSync(cssPath, "utf-8");

  // Rule 1: Top-level cascade layer declaration
  assert.match(
    cssContent,
    /@layer\s+ds-base,\s*ds-preset,\s*ds-utilities;/,
    "Must declare cascade layer order (@layer ds-base, ds-preset, ds-utilities;)"
  );

  // Rule 2: No flawed :root:not([data-ds-preset]) selector
  assert.equal(
    cssContent.includes(":root:not([data-ds-preset])"),
    false,
    "Must not use :root:not([data-ds-preset]) due to (0,2,0) specificity trap"
  );

  // Rule 3: Base default layer contains :root tokens
  const baseMatch = cssContent.match(/@layer\s+ds-base\s*\{[\s\S]*?:root\s*\{([\s\S]*?)\}/);
  assert.ok(baseMatch, "@layer ds-base must define :root tokens");
  const baseBlock = baseMatch?.[1];
  if (!baseBlock) throw new Error("Base token block must be captured");
  assert.ok(baseBlock.includes("--agentfx-sem-bg:"));
  assert.ok(baseBlock.includes("--agentfx-sem-surface-raised:"));
  assert.ok(baseBlock.includes("--agentfx-sem-border:"));
  assert.ok(baseBlock.includes("--agentfx-sem-accent:"));

  // Rule 4: Presets wrapped in @layer ds-preset
  const presetMatch = cssContent.match(/@layer\s+ds-preset\s*\{([\s\S]*?)\n\}/);
  assert.ok(presetMatch, "@layer ds-preset must exist");
  const presetBlock = presetMatch?.[1];
  if (!presetBlock) throw new Error("Preset block must be captured");
  assert.ok(presetBlock.includes('[data-ds-preset="minimal"]'));
  assert.ok(presetBlock.includes('[data-ds-preset="enterprise"]'));

  // Rule 5: Dimensioned line height token
  assert.match(
    cssContent,
    /--agentfx-line-height:\s*\d+(?:\.\d+)?(px|rem|em|ch)\s*;/,
    "Token --agentfx-line-height must declare dimension unit"
  );

  // Rule 6: Card block size token exists for deterministic zero CLS
  assert.ok(
    cssContent.includes("--agentfx-card-block-size:"),
    "Fixed card block size token must exist"
  );

  // Rule 7: Base :root fallback and minimal preset must define identical --agentfx-sem-bg
  const baseBg = baseBlock.match(/--agentfx-sem-bg:\s*([^;]+);/)?.[1]?.trim();
  const minimalBlock = presetBlock.match(/\[data-ds-preset="minimal"\]\s*\{([\s\S]*?)\}/)?.[1];
  const minimalBg = minimalBlock?.match(/--agentfx-sem-bg:\s*([^;]+);/)?.[1]?.trim();
  assert.equal(baseBg, "oklch(0.18 0.01 260)", "Base root fallback bg must be oklch(0.18 0.01 260)");
  assert.equal(minimalBg, baseBg, "Base fallback and minimal preset must define identical bg tokens");
});
