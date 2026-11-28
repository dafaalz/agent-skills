# UI states, contrast pairs, form recovery, and API resilience

Build resilient interfaces covering all eight interactive states, non-shifting form layouts, interrupted pointer gestures, contrast-paired surface flips, and cancellable network recovery.

## 1. Eight interactive states and focus mechanics

Every interactive control must implement explicit visual and semantic treatments across all eight states:
- **Default.** Resting semantic fill and `1px` border (`var(--color-rule-2)`).
- **Hover (guarded by `@media (hover: hover) and (pointer: fine)`).** Subtle background tint (`4-6%`), `1px` shift, or hairline highlight; never leave sticky hover states on touchscreens.
- **Focus (`:focus-visible`).** Instant `2-3px` solid outline with `2px` offset (`outline: 2px solid transparent` reserved at rest so layout never shifts; `>= 3:1` contrast against both element and page; `outline-transparent` fallback when paired with Tailwind rings so Windows High Contrast Mode never drops focus rings). Never transition focus outline opacity.
- **Active.** Push compression (`scale-[0.98]` or `translateY(1px)`), never on overlay-anchoring select/combobox triggers (`UIM-INV-11`).
- **Disabled.** Three redundant channels (`opacity: 0.55`, `cursor: not-allowed`, native `disabled` or `aria-disabled="true"`).
- **Loading.** Inline spinner/indicator matching button width or skeleton screens (`> 1000ms` waits); keep text inputs editable while async checks run, disabling only duplicate submission.
- **Error & Success.** Pair semantic borders (`aria-invalid="true"`) with `aria-describedby` helper messages and non-color icons; reserve celebratory toasts for asynchronous outcomes and keep visible saves quiet.

## 2. Input state no-layout-shift contract

Keep `border-width: 1px` constant across default, hover, focus, error, and disabled states (`outline: 2px solid transparent; outline-offset: 1px;`). Match form input heights directly to adjacent action buttons (`>= 48px` under `@media (pointer: coarse)` or `>= 24x24px` fine base with `>= 8px` inter-target gap), reserve a `24px` trailing glyph slot, place persistent visible labels `4-8px` above inputs, validate on `onBlur` then live `onInput`, and give the helper/error slot `min-height: 1lh` so error messages never jump page layout.

Respect native control semantics: `resize: vertical` + `min-height: 6rem` on `<textarea>`; preserve native `<select>` keyboard behavior unless matching ARIA APG; set `accent-color: var(--color-accent)` on checkboxes/switches; apply expandable hit areas (`>= 48px` coarse touch) on range slider thumbs and compact icon triggers; style `<input type="file">` via wrapped `<label>`. Enforce `maxlength`, `pattern`, `inputmode`, and server-side validation alongside client checks.

## 3. Contrast pairs and surface-flip rules

Compute WCAG 2.1 (`>= 4.5:1` body/placeholder, `>= 3:1` large text, icons, focus rings) and APCA (`>= Lc 60` body, `>= Lc 45` UI/large) across every rendered `(color, background-color)` pair:
1. **Flipped dark sections.** Every selector flipping background dark (`background: var(--color-ink)` or dark per-theme block) MUST declare light foreground text (`color: var(--color-paper)`) in the same rule so children never suffer ink-on-ink collapse.
2. **Accent fills (`--color-accent-ink`).** Never hardcode `color: white` on `--color-accent`; pair every fill with verified `--color-accent-ink` (`>= Lc 60` / `4.5:1`).
3. **Focus & muted surfaces.** Verify `--color-muted` against `--color-paper-3` (step up to `--color-neutral` when needed) and confirm `--color-focus` clears `>= 3:1` on both button fills and underlying canvas.

## 4. Overlays, empty states, and hardening extremes

Use native `<dialog>` (`showModal()`, centered via `position: fixed; inset: 0; margin: auto; height: fit-content; max-height: min(80vh, 40rem);`) or Top-Layer `popover` (`inert` background, Esc + backdrop + Close button, focusing first interactive control, and `position: fixed; inset: 0; display: grid; place-items: center;` on custom portals so overlays never strand in top-left corners). Prefer instant execution with a `5-10s` Undo toast over confirmation modals; reserve confirmation dialogs (with typed target confirmation) solely for permanent irreversible destruction.

Structure empty states around what belongs here, why it matters, and a single create/reset CTA across five modes (first use, user cleared, zero results + filter reset, missing permissions, fetch error + retry), keeping onboarding dismissible (`localStorage` completion flags) without trapping users in blocking modal tours.

Harden components against extreme text (`100+` chars, single chars, emoji, RTL, CJK, `30%` translation headroom), large lists (`1000+` rows virtualized/paginated), offline/3G throttling, rapid multi-submit clicks, and **interrupted pointer gestures** on sliders/drag surfaces (ignore secondary fingers mid-drag; clear drag state and release capture cleanly on `pointercancel`, `lostpointercapture`, outside release, and window `blur`; report the exact test method used, whether emulated viewport, synthesized touch, browser engine, or physical hardware).

## 5. Async network resilience (`AbortController`, retry backoff, rollback)

```typescript
let activeController: AbortController | null = null;

export async function searchEntities<T>(query: string): Promise<T[]> {
  activeController?.abort();
  activeController = new AbortController();

  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
      signal: activeController.signal,
    });
    if (!response.ok) throw new Error(`Search failed (${response.status})`);
    return (await response.json()) as T[];
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return [];
    throw error;
  }
}

export async function fetchIdempotentWithRetry<T>(fn: () => Promise<T>, retries = 3, delayMs = 500): Promise<T> {
  try {
    return await fn();
  } catch (error) {
    if (retries <= 0) throw error;
    const jitter = Math.random() * delayMs;
    await new Promise((resolve) => setTimeout(resolve, delayMs + jitter));
    return fetchIdempotentWithRetry(fn, retries - 1, delayMs * 2);
  }
}
```

Restrict automatic retries strictly to idempotent methods (`GET`, `HEAD`, `PUT`) or `POST` requests bearing an explicit idempotency key. For optimistic toggles, snapshot prior local state, update immediately, and roll back cleanly with a retry trigger on non-2xx responses; preserve unsaved form drafts during HTTP `400`/`401`/`403`/`404`/`429`/`500` errors, debounce search at `300ms`, throttle scroll listeners, and abort pending requests on unmount.
