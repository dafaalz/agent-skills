# Cognitive psychology, heuristics, and UX scoring

Audit interfaces against human working memory limits, perception laws, usability heuristics, and quantitative visual and UX scoring rubrics.

## 1. Mathematical cognitive and motor limits

- **Fitts's Law.** `MT = a + b * log2(D / W + 1)`. Maintain minimum `24x24px` targets for fine pointers (WCAG 2.2 SC 2.5.8) and `48x48px` targets (`>= 8px` gap, `>= 24px` center-to-edge clearance) under `@media (pointer: coarse)`. Screen edges provide infinite target width for cursor travel.
- **Hick-Hyman Law.** `RT = b * log2(n + 1)` (weighted entropy `b * sum(p_i * log2(1 / p_i))`, where `b ~ 150-200ms/bit`). Cap primary top navigation at 5 to 7 choices; increasing options from 4 to 16 doubles decision latency. Search-filter selects exceeding 10 options (`15+` flagged as `AA-30`).
- **Working memory (Miller & Cowan).** Unrehearsed capacity is `4 +/- 1` chunks (3 to 5 units). Format long numbers (OTP, card, phone) into 3 to 4 character chunks and group related form inputs to 4 to 5 fields per fieldset (`AA-28`).
- **Choice overload (Iyengar & Lepper).** Restrict pricing matrices to 3 or at most 4 packages.
- **Doherty Threshold & INP.** Acknowledge input `< 100ms` (INP `< 200ms`); keep smooth routing within `100-300ms` (human cognitive flow `< 400ms`); bridge `400-1000ms` waits with skeleton loaders (`AA-20`); show determinate progress beyond `1000ms`.

## 2. Cognitive load and Gestalt organization

Manage John Sweller's three loads systematically: reduce **intrinsic load** via progressive disclosure, smart defaults, and step wizards; eliminate **extraneous load** (decorative borders, misplaced labels) by keeping labels directly above inputs and inline errors beneath them; strengthen **germane load** through live visual feedback and domain metaphors.

Enforce Gestalt grouping rules:
- **Proximity.** Vertical label-to-input gap must satisfy `S_label <= 0.33 * S_group`.
- **Similarity & Continuity.** Bind primary actions to uniform semantic tokens; use linear single-column forms and expose peeking edges on horizontal carousels.
- **Closure & Figure-Ground.** Use geometry-matched skeletons (`AA-25`) and modal scrims (`AA-32`) to isolate focal dialogs from scrolled backgrounds.

Apply behavioral safeguards: close flows positively (**Peak-End Rule**), show step progress and autosave drafts on multi-step tasks exceeding 60 seconds (**Zeigarnik Effect**), limit primary visual salience to one CTA per viewport (**Von Restorff Effect**), and preserve external navigation conventions (**Jakob's Law**).

## 3. Usability heuristics and ergonomic standards

Evaluate interactive flows across Jakob Nielsen's 10 Heuristics (scored `0` to `4` each) alongside Don Norman's signifier/constraint principles, Shneiderman's 8 Golden Rules, Tognazzini's First Principles, ISO 9241-11 (`TCR >= 78%` cross-industry / `>= 95%` transactional, `SEQ >= 5.5`, `SUS > 68`, `>= 80` Grade A), ISO 9241-110, Dieter Rams's restraint rules (`< 200KB` asset discipline, prune `< 2%` adoption bloat), and Gerhardt-Powals's workload reduction:

1. **Visibility of status.** Active feedback `< 100-1000ms`, determinate progress `> 1000ms`, offline persistence banners.
2. **Match system and real world.** Zero raw DB columns or socket codes; native `Intl` locale formats; workflow-ordered IA.
3. **User control and freedom.** 5 to 10s undo toast (`INV-6`/`AA-17`); Escape + close button + backdrop click on modals; intact browser Back behavior.
4. **Consistency and standards.** Identical CTA placement, tokens, and icons (`magnifier = search`, never filter).
5. **Error prevention.** Input constraints/masks, typed resource confirmation on irreversible deletes (`AA-18`), warnings on high-impact toggles.
6. **Recognition rather than recall.** Visible password criteria, active filter chips above tables, wizard state summaries.
7. **Flexibility and efficiency.** Full keyboard paths, multi-select batch actions, visible shortcut hints.
8. **Aesthetic and minimalist design.** Maximum three heading scale levels per viewport; progressive disclosure for secondary metadata.
9. **Error diagnosis and recovery.** Plain recovery copy inline (`aria-describedby`), preserved input drafts (`INV-7`/`AA-19`), one-click network retry.
10. **Help and documentation.** Task-oriented inline popovers and instructive empty states (`AA-29`).

## 4. Heuristic scoring rubric, dual assessment, and visual scorecard

When running structured UX critiques:
- **Dual isolated assessment.** Evaluate Design Specificity and UX heuristics *before* inspecting deterministic DOM/static detector outputs so detector noise does not anchor human judgment. State the execution path explicitly when sub-agents are unavailable (`Single-context degraded`).
- **Heuristic `0-4` scale & `n/a` renormalization.** `0` Missing/broken, `1` Major gaps, `2` Partial, `3` Good with minor gaps, `4` Excellent. On Persuade or Experience surfaces where *Flexibility/Shortcuts (#7)* or *Documentation (#10)* genuinely do not apply, mark `n/a` with a one-line reason and divide by `applicable_max = 4 * scored_count`: `>= 90%` Excellent (`36-40/40`), `>= 70%` Good (`28-35/40`), `>= 50%` Acceptable (`20-27/40`), `>= 30%` Poor (`12-19/40`), `< 30%` Critical (`0-11/40`).
- **Design Specificity Verdict.** Lead with whether composition, interaction, and vocabulary feel authored for the target domain rather than interchangeable across unrelated apps.
- **Five-dimension visual scorecard (qualitative, `advisory` channel unless blocking WCAG rule triggers).** Verify token traceability, squint-test hierarchy (`>= 2.5:1` display-to-body ratio), palette/type restraint (`<= 4` brand/semantic colors, `<= 2` font families), deletion test pruning, and AI cliché elimination.
- **Prioritized findings.** Rank top 3 to 5 Priority Issues (`P0` Blocking, `P1` Major WCAG -> `blocking`; `P2` Minor, `P3` Polish -> `advisory`), list Concrete Persona Red Flags, and route visual fixes to `frontend-design` or motion fixes to `ui-motion`.
