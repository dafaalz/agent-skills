# Aesthetic style presets and surface patterns

Architecture, token matrices, cascade isolation, and surface-mode guidance for the six canonical presets, AI agent interfaces, and CSS Subgrid containment. Static genre rules live in `assets/genres/` and theme token files live in `assets/themes/`.

## 1. Three-tier token taxonomy and Tailwind v4 isolation

Tailwind v4 merges `@theme` blocks at compile time. Isolate runtime presets across three layers so switching `data-ds-preset` never collides with bundler order:

```css
@layer ds-base, ds-preset, ds-utilities;

@layer ds-utilities {
  @theme inline {
    --color-bg: var(--agentfx-sem-bg);
    --color-surface-raised: var(--agentfx-sem-surface-raised);
    --color-border: var(--agentfx-sem-border);
    --color-accent: var(--agentfx-sem-accent);
  }
}

@layer ds-base {
  :root {
    --agentfx-sem-bg: oklch(0.18 0.01 260);
    --agentfx-sem-surface-raised: oklch(0.22 0.01 260);
    --agentfx-sem-border: oklch(0.30 0.01 260);
    --agentfx-sem-accent: oklch(1.0 0 0);
    --agentfx-line-height: 1.5rem;
    --agentfx-card-block-size: 140px;
  }
}

@layer ds-preset {
  [data-ds-preset="minimal"] {
    --agentfx-sem-bg: oklch(0.18 0.01 260);
    --agentfx-sem-surface-raised: oklch(0.22 0.01 260);
    --agentfx-sem-border: oklch(0.30 0.01 260);
    --agentfx-sem-accent: oklch(1.0 0 0);
  }
  [data-ds-preset="enterprise"] {
    --agentfx-sem-bg: oklch(0.98 0 0);
    --agentfx-sem-surface-raised: oklch(1.0 0 0);
    --agentfx-sem-border: oklch(0.88 0 0);
    --agentfx-sem-accent: oklch(0.55 0.22 255);
  }
  [data-ds-preset="glow"] {
    --agentfx-sem-bg: oklch(0.10 0.02 260);
    --agentfx-sem-surface-raised: oklch(0.16 0.03 260);
    --agentfx-sem-border: rgba(59, 130, 246, 0.25);
    --agentfx-sem-accent: oklch(0.65 0.24 250);
  }
  [data-ds-preset="ios"] {
    --agentfx-sem-bg: oklch(0.98 0 0);
    --agentfx-sem-surface-raised: rgba(255, 255, 255, 0.7);
    --agentfx-sem-border: rgba(255, 255, 255, 0.2);
    --agentfx-sem-accent: oklch(0.60 0.20 250);
  }
  [data-ds-preset="brutalist"] {
    --agentfx-sem-bg: oklch(0.98 0 0);
    --agentfx-sem-surface-raised: oklch(0.95 0 0);
    --agentfx-sem-border: oklch(0 0 0);
    --agentfx-sem-accent: oklch(0.85 0.18 95);
  }
}
```

Use `--agentfx-sem-*` prefixes to prevent collisions; never emit `--color-*: initial` inside presets. Unknown `[data-ds-preset]` values fall back safely to `@layer ds-base`. Wrap host CSS in `@layer ds-host` so unlayered host styles cannot override preset layers; inspect conflicts with `detectUnlayeredHostCollision()`. Remember `!important` and inline `:root` styles invert layer order.

## 2. Six canonical presets and genre alignment

| Preset | Archetype and genre link | Geometry | Surface and lighting | Shadows and elevation |
| --- | --- | --- | --- | --- |
| minimal | Dev tools, SaaS (`modern-minimal`) | `border-border`, `rounded-xl` | Flat `bg-card`, monochrome | `shadow-none` or `shadow-sm` |
| origin | Stripe/Cal craft | `border-border/70`, `rounded-2xl`, inset ring | Subtle vertical gradient, light glass | Micro-shadow + top specular highlight |
| enterprise | Admin ERP, CRM, grids | `border-border`, `rounded-md`, compact padding | High contrast, neutral cells | Minimal `shadow-sm`, zero blur |
| glow | AI, Web3 (`atmospheric`, dose-capped) | `border-border/60`, `rounded-2xl` | Radial spotlight `::before` wash | `shadow-2xl`, ambient `backdrop-blur-xl` |
| ios | Mobile web, PWA | `border-white/20 dark:border-white/10`, `rounded-3xl` | Translucent glass `backdrop-blur-2xl` | Soft diffuse ambient shadow |
| brutalist | Creative studios (`editorial` / `playful`) | `border-2 border-foreground`, `rounded-none` | High-contrast flat fills, saturated pop | `shadow-[4px_4px_0px_0px_currentColor]` |

**Token matrices (use explicit `transition-[...]` and forced-colors-safe `:focus-visible` outlines, never `transition-all` or unguarded `outline-none`):**
- **Minimal.** Card `rounded-xl border border-border bg-card p-5 text-card-foreground shadow-sm`; Primary `rounded-lg bg-foreground text-background font-medium hover:bg-foreground/90 transition-colors shadow-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-foreground`; Secondary `rounded-lg border border-border bg-background text-foreground font-medium hover:bg-muted/60 transition-colors`; Input `rounded-lg border border-border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-2 focus-visible:outline-transparent focus-visible:border-foreground focus-visible:ring-1 focus-visible:ring-foreground/20`; Badge `rounded-md border border-border bg-muted/50 px-2 py-0.5 text-xs font-medium`.
- **Origin.** Card `rounded-2xl border border-border/70 bg-gradient-to-b from-card to-card/90 p-5 shadow-sm ring-1 ring-white/5 backdrop-blur-sm`; Primary `rounded-xl bg-primary text-primary-foreground font-semibold shadow-[0_1px_2px_rgba(0,0,0,0.1),0_0_0_1px_rgba(255,255,255,0.1)_inset] hover:brightness-105 active:scale-[0.98] transition-[filter,transform] duration-150`; Secondary `rounded-xl border border-border/80 bg-card/80 text-foreground font-medium shadow-sm hover:bg-muted/70 active:scale-[0.98] transition-[background-color,transform] duration-150`; Input `rounded-xl border border-border/80 bg-card/70 px-3.5 py-2 text-sm shadow-inner focus-visible:outline-2 focus-visible:outline-transparent focus-visible:border-primary focus-visible:ring-2 focus-visible:ring-primary/20 transition-[border-color,box-shadow] duration-150`; Badge `rounded-full border border-primary/20 bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary shadow-sm`.
- **Enterprise.** Card `rounded-lg border border-border bg-card p-4 shadow-sm`; Primary `rounded-md bg-primary text-primary-foreground text-xs font-semibold px-3 py-1.5 hover:bg-primary/90 transition-colors`; Secondary `rounded-md border border-border bg-secondary text-secondary-foreground text-xs font-medium px-3 py-1.5 hover:bg-muted transition-colors`; Input `rounded-md border border-border bg-background px-2.5 py-1.5 text-xs focus-visible:outline-2 focus-visible:outline-transparent focus-visible:border-primary focus-visible:ring-1 focus-visible:ring-primary`; Badge `rounded border border-border bg-muted px-1.5 py-0.5 text-[11px] font-semibold tracking-tight`.
- **Glow.** Card `relative rounded-2xl border border-border/60 bg-gradient-to-b from-card/80 to-card/40 p-6 shadow-2xl backdrop-blur-xl overflow-hidden before:absolute before:inset-0 before:bg-[radial-gradient(circle_at_50%_0%,rgba(59,130,246,0.15),transparent_70%)]`; Primary `rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-medium shadow-[0_0_20px_rgba(79,70,229,0.4)] hover:brightness-110 active:scale-[0.98] transition-[filter,transform,box-shadow] duration-150`; Secondary `rounded-xl border border-blue-500/30 bg-card/60 text-foreground font-medium hover:border-blue-500/50 active:scale-[0.98] transition-[border-color,background-color,transform] duration-150`; Input `rounded-xl border border-border/80 bg-background/60 px-3.5 py-2.5 text-sm backdrop-blur-md focus-visible:outline-2 focus-visible:outline-transparent focus-visible:border-blue-500 focus-visible:ring-2 focus-visible:ring-blue-500/30`; Badge `rounded-full border border-blue-500/40 bg-blue-500/10 px-3 py-0.5 text-xs font-medium text-blue-400`.
- **iOS.** Card `rounded-3xl border border-white/20 dark:border-white/10 bg-white/70 dark:bg-zinc-900/70 p-5 shadow-xl backdrop-blur-2xl`; Primary `rounded-2xl bg-blue-500 text-white font-semibold py-2.5 px-4 shadow-md hover:bg-blue-600 active:scale-95 transition-[background-color,transform] duration-150`; Secondary `rounded-2xl bg-zinc-200/80 dark:bg-zinc-800/80 text-foreground font-semibold py-2.5 px-4 backdrop-blur-lg active:scale-95 transition-[background-color,transform] duration-150`; Input `rounded-2xl border border-black/5 dark:border-white/10 bg-zinc-100/80 dark:bg-zinc-800/80 px-4 py-3 text-sm backdrop-blur-xl focus-visible:outline-2 focus-visible:outline-transparent focus-visible:ring-2 focus-visible:ring-blue-500/40`; Badge `rounded-full bg-zinc-200 dark:bg-zinc-800 px-3 py-1 text-xs font-semibold`.
- **Brutalist.** Card `rounded-none border-2 border-foreground bg-background p-5 shadow-[4px_4px_0px_0px_currentColor]`; Primary `rounded-none border-2 border-foreground bg-primary text-primary-foreground font-bold px-4 py-2 shadow-[3px_3px_0px_0px_currentColor] active:translate-x-[3px] active:translate-y-[3px] active:shadow-none transition-[transform,box-shadow] duration-100`; Secondary `rounded-none border-2 border-foreground bg-background text-foreground font-bold px-4 py-2 shadow-[3px_3px_0px_0px_currentColor] active:translate-x-[3px] active:translate-y-[3px] active:shadow-none transition-[transform,box-shadow] duration-100`; Input `rounded-none border-2 border-foreground bg-background px-3 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-foreground focus-visible:shadow-[4px_4px_0px_0px_currentColor]`; Badge `rounded-none border-2 border-foreground bg-yellow-300 text-black px-2 py-0.5 text-xs font-black uppercase tracking-wider`.

## 3. Tactile 3D, dark elevation, and AI agent surfaces

Use stepped neutrals (`#101010`, `#151515`, `#1c1c1c`, `#242424`) with subtle top hairline highlights (`box-shadow: inset 0 1px 0 0 rgba(255, 255, 255, 0.08)`) and tactile press feedback (`active:translate-y-[1px] active:shadow-none`). Standard AI surface modules:

```html
<div class="relative rounded-2xl border border-border/80 bg-card p-3 shadow-sm focus-within:ring-2 focus-within:ring-primary/20">
  <textarea class="w-full resize-none bg-transparent text-sm text-foreground focus-visible:outline-2 focus-visible:outline-transparent" rows="2" placeholder="Ask about deployment metrics..."></textarea>
  <div class="mt-2 flex items-center justify-between border-t border-border/40 pt-2">
    <div class="flex items-center gap-1.5"><!-- model selector and context pills --></div>
    <button type="button" class="rounded-xl bg-primary px-3 py-1.5 text-xs font-semibold text-primary-foreground">Send prompt</button>
  </div>
</div>
```

Pair prompt docks with expandable thinking accordions (status badge + token stream timer) and bordered tool-execution cards (invocation header, parameters, collapsible stdout/JSON payload, status icon).

## 4. Subgrid containment and blur isolation guards

When animating or scoping components inside CSS Subgrids and container queries:
1. **Path A (Layout containment).** Apply `contain: layout style; position: relative;` on child cell wrappers only for strictly bounded local overlays (`data-local-overlay`).
2. **Path B (Style containment only).** Omit `contain: layout` on `.cell` when cells host un-portaled dropdowns or tooltips wider than the track; guard inner `.cell-content` with `@supports (contain: style) { .cell-content { contain: style; } }` (WebKit omits `contain: style` safely). Portal viewport-wide overlays to `document.body`.
3. **Container track sizing.** Set `inline-size: 100%; min-inline-size: 0;` on elements declaring `container-type: inline-size` so `auto` grid tracks never collapse.
4. **Skeleton & Blur guards.** Bind text skeletons using explicit unit length tokens (`--agentfx-line-height: 1.5rem`) and `--agentfx-card-block-size`, while keeping prose typography `line-height` unitless (`1.5` or `--line-height-body: 1.5` per `ui-ux-review` AA-6) so skeleton length math never collides with prose line-height; never wrap spring-animated subtrees inside `backdrop-filter` or `filter: blur()`.
