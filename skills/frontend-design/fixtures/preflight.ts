/**
 * Dev-mode preflight scanner detecting unlayered host CSS collisions.
 * Unlayered CSS declarations on :root always defeat @layer ds-*, regardless of import order.
 * This scanner warns developers if the host inadvertently defines unlayered --agentfx-sem-* tokens.
 */
export function detectUnlayeredHostCollision(): string[] {
  if (typeof document === "undefined" || !document.styleSheets) return [];
  const collisions: string[] = [];

  for (const sheet of Array.from(document.styleSheets)) {
    try {
      const rules = sheet.cssRules || sheet.rules;
      if (!rules) continue;
      for (const rule of Array.from(rules)) {
        if (
          rule instanceof CSSStyleRule &&
          rule.selectorText === ":root" &&
          !rule.parentRule // Parent rule is null when outside any @layer, @media, etc.
        ) {
          const text = rule.style.cssText;
          if (text.includes("--agentfx-sem-")) {
            collisions.push(sheet.href ?? "<inline>");
          }
        }
      }
    } catch {
      // Cross-origin stylesheet access restriction - safely ignore
    }
  }

  if (collisions.length > 0 && typeof console !== "undefined" && typeof console.warn === "function") {
    console.warn(
      "[agentfx] Host CSS unlayered declares --agentfx-sem-* in:",
      collisions,
      "— skill preset values will be superseded. Wrap host overrides in a @layer (e.g. @layer ds-host) or avoid unlayered --agentfx-sem-* declarations."
    );
  }

  return collisions;
}
