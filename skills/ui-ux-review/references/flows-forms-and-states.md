# Flows, onboarding, personas, forms, states, and mobile touch

Audit end-to-end user tasks, onboarding time-to-value, persona failure modes, form recovery, six-state latency handling, and one-handed mobile ergonomics.

## 1. Information architecture, task flows, and dead scroll

Evaluate structure across Rosenfeld & Morville's four IA pillars (organization, labeling, navigation, search), Morville's Honeycomb (findability first), Garrett's five planes (surface polish cannot rescue structural confusion), and Krug's scannability laws (users satisfice; omit needless words). Apply 80/20 progressive disclosure so 80% of common tasks appear directly and 20% advanced settings sit behind explicit expandable containers or wizards.

Measure navigation health quantitatively:
- **Task Completion Rate (TCR).** `(Completed / Attempted) * 100%` (benchmark `>= 78%` general, `>= 95%` transactional).
- **Lostness Metric.** `L = sqrt(((N / S) - 1)^2 + ((R / N) - 1)^2)`, where `N` is unique pages visited, `S` is total page visits, `R` is optimal minimum pages (`L < 0.4` optimal, `0.4-0.5` hesitation, `L > 0.5` disoriented looping).
- **Funnel Drop-off & Telemetry.** `((Step_N - Step_N+1) / Step_N) * 100%`; inspect rage clicks (`3-5` clicks in 1s), dead clicks, and high field idle duration.
- **IA Patterns & Flaws.** Use hierarchical trees with cross-links, mutually exclusive faceted filters updating counts, safe-triangle mega-menus, static active breadcrumbs (`Root > Group > Current`), and sandboxed hub-and-spoke flows. Reject icon-only mystery navigation, pogo-sticking cards lacking preview metrics, depth `> 3-4` clicks, and infinite-scroll traps hiding footers.
- **Dead-scroll zones (`AA-31`).** Any sticky pin or scroll travel `> 300px` or `> 50vh` producing zero visual state change constitutes dead scroll; synchronize sticky pins directly to active timeline bounds and show persistent chapter indicators.

## 2. Onboarding time-to-value and persona testing

Onboarding succeeds only when users reach their "aha moment" fast (`< 3` minutes), not when every feature is documented up front:
- **Core principles.** Show working sample templates rather than blank screens; allow experienced users to skip onboarding (`Skip` / `Explore on my own`); teach the `20%` driving `80%` of value via contextual tooltips (`<= 3-7` tour steps, replayable, interactive controls) and actionable empty states.
- **Setup restraint.** Minimize required upfront fields, explain non-obvious requests, use smart defaults, and celebrate real first success without obstructing the next action.

Select 2 to 3 relevant personas (derive 1 to 2 product-specific personas only when verified `AGENTS.md` / `DESIGN.md` context exists; never invent audience traits) and trace concrete failures:

| Archetype | Core profile | Key red flags to report |
| --- | --- | --- |
| **Alex** (Power User) | Seeks shortcuts, batch edits, Escape handling, `< 60s` task speed | Forced unskippable tours, missing keyboard paths, sluggish unskippable motion, single-row bottlenecks |
| **Jordan** (First-Timer) | Literal reader needing orientation in `< 5s` | Icon-only sidebar nav, raw backend jargon, missing undo/back safety, silent completions |
| **Sam** (A11y-Dependent) | Keyboard, screen reader, `200%` zoom, WCAG `>= 4.5:1` contrast | Click-only `div` triggers, missing `:focus-visible`, color-only states, unannounced live regions |
| **Riley** (Stress Tester) | Probes `0`/`1000` items, emoji, RTL, mid-flow refresh | Silent failures, raw stack traces, unhelpful empty states, lost draft state on refresh/Back |
| **Casey** (Distracted Mobile) | One-handed thumb use, interrupted, throttled 3G | Primary CTA in top Hard Zone, tab-switch state loss, oversized text inputs replacing selects, `< 48px` coarse targets |

Recommend selecting Jordan/Riley/Casey for landing pages, Alex/Sam for admin/analytics dashboards, and Jordan/Sam/Casey for onboarding or wizards.

## 3. Forms, validation lifecycle, and mistake-proofing

- **Single-column top-aligned labels.** Multi-column zig-zagging adds up to `20%` field omissions (`AA-16`; allow inline grouping only for First/Last Name, City/State/Postal, Exp Month/Year). Avoid floating labels that shrink below readable contrast or clip.
- **Reward early, punish late (`AA-14`).** Never validate errors on first keystroke; evaluate on `onBlur`, then switch invalid fields to live `onInput` (`300ms` debounce) to clear errors immediately upon fix. Reserve initial real-time updates for non-punitive aids (password criteria checklists, `400ms` username availability, character counts). Keep submit buttons enabled and move focus to an Error Summary or first invalid field (`AA-15`), linked via `aria-describedby` and `aria-invalid="true"`.
- **Poka-Yoke & Double-submit prevention.** Lock submit buttons immediately without shifting button width, apply container pointer guard + `AbortController`, pair server idempotency UUIDs with Post/Redirect/Get (`303`), disable invalid past dates, set `inputmode="numeric"`, autofill locale defaults, accept spaces/hyphens per Postel's Law (`AA-27`), provide a password reveal toggle (`AA`, cuts mobile password typos up to `30%`), and run Luhn checks on `onBlur`.
- **Forgiveness & Draft Persistence.** Execute reversible deletions immediately with a `5-10s` undo toast (`AA-17`); reserve confirmation dialogs for permanent destruction (`typed resource confirmation` + `3s` countdown). Autosave form drafts (`500ms` debounce to `localStorage`/IndexedDB until HTTP `200`/`201`) and authenticate expired sessions in-place rather than wiping form inputs (`AA-19`). Remove Form Reset buttons completely.

## 4. Latency tiers, skeletons, optimistic rollback, and 6 states

Match UI feedback to RAIL/Miller/Nielsen bounds:
- **`0-100ms`.** Immediate button press/active state (`< 50ms` response) with zero spinners.
- **`100-1000ms`.** Defer loading spinners `300ms` to prevent flash flicker, then show localized inline indicators (`AA-20`).
- **`> 1000ms`.** Render layout-matched skeleton screens (`1.5-2.0s` shimmer) up to 10s, or determinate progress (`%`, ETA, cancel trigger) beyond 10s (`AA-25`). Keep per-frame animation within `16ms` (`10ms` JS budget) and LCP `< 2.5s`.

For idempotent low-risk toggles (favorites, read flags), snapshot local state, update optimistically, and on failure smoothly revert via a non-blocking retry toast while preserving user input. Verify all **Six States** explicitly: *Empty* (distinguish first-use, user-cleared, error+retry, and filtered zero-results+reset), *Partial* (skeleton fill + offline/stale sync badge), *Loading*, *Error* (banner + inline `aria-describedby`), *Success* (toast+undo or receipt screen), and *Rollback*.

## 5. Mobile touch ergonomics and thumb zones

Account for Hoober grip distribution (`49%` one-handed thumb, `36%` cradled, `15%` two-handed -> `~75%` thumb-driven) and Josh Clark's zones:
- **Natural Zone (bottom third).** Pin 3 to 5 primary destination tabs, sticky bottom CTAs (`padding-bottom: max(1rem, env(safe-area-inset-bottom))`), and interactive modal bottom sheets with detents and swipe-down dismiss.
- **Stretch Zone (middle third).** Place filter chips and scrollable cards.
- **Hard / Ow Zone (top corners).** Never park primary actions or frequent CTAs (`AA-26`), and keep permanent destructive triggers isolated out of casual lower-corner thumb rest spots.
- **Touch targets (`INV-5`).** Require `>= 24x24px` (`24px` center spacing) for fine pointers (WCAG 2.2 AA) and `>= 48x48px` (`>= 8px` inter-target gap, `>= 24px` center-to-edge clearance) under `@media (pointer: coarse)`. Expand compact icon hits cleanly via transparent padding or pseudo-elements (`after:absolute after:-inset-2`).
