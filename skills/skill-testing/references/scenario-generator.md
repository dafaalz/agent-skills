# Scenario generator for empirical skill testing

Framework for deconstructing golden production references and generating three contrasting, domain-calibrated stress scenarios across `ui`, `backend`, and `writing` adapters.

## 1. Golden benchmark deconstruction protocol

When the user supplies a golden reference file or URL, extract its structural invariants before authoring scenarios:
1. **Execution pipeline.** Identify rendering layers, state machines, transaction boundaries, or rhetorical cadence.
2. **Quantitative constants.** Record exact timing budgets, spring stiffness or damping constants, query complexity bounds, or sentence-length variance targets.
3. **Failure boundary.** Identify what breaks when rules are applied naively (for example, decorative transitions slowing down keyboard command palettes, or defensive boilerplate obscuring CLI error tables).

Encode these extracted invariants directly into the three master scenario prompts without mentioning Candidate A or Candidate B.

## 2. Visual frontend and UI motion archetypes (`ui` adapter)

Size budget is strictly under 150 lines of self-contained HTML, CSS, and JavaScript using only pinned CDN versions specified in the arena orchestration contract.

### Scenario 1. High-frequency transactional utility
- **Component.** Keyboard-driven command palette modal or accessible combobox filter.
- **Stress axis.** Immediate input response, `Escape` and `ArrowDown` and `Enter` keyboard handling, ARIA `role="dialog"` or `role="listbox"` semantics, sub-200ms transition cap, zero decorative blur or spring overshoot.
- **Pass invariant.** Keyboard navigation works end-to-end with zero console errors and zero layout thrashing.

### Scenario 2. Tactile dynamic interaction
- **Component.** Pointer-tracking spotlight metric card or magnetic segmented tab indicator.
- **Stress axis.** `requestAnimationFrame` pointer coordinate updates (`--sx`, `--sy`), `getBoundingClientRect()` caching on resize, damped spring interpolation, and `prefers-reduced-motion` fallback.
- **Pass invariant.** Smooth 60fps pointer response without synchronous layout reads inside `pointermove`.

### Scenario 3. Expressive editorial or narrative component
- **Component.** Hero editorial card with `clip-path` curtain reveal and staggered kinetic headline entrance.
- **Stress axis.** Asymmetric easing (`cubic-bezier(0.16, 1, 0.3, 1)`), 50ms child stagger intervals, GPU-composited `transform` and `opacity` properties, and crisp typography hierarchy.
- **Pass invariant.** Visual reveal completes cleanly within 900ms and settles into a static, readable final state.

## 3. Backend logic and architecture archetypes (`backend` adapter)

Size budget is strictly under 200 lines of self-contained TypeScript (`.ts`) or Python (`.py`) including zero-dependency inline `assert` verification tests at the bottom of the file so `node --experimental-strip-types` or `python3` executes them directly during pre-flight checks.

### Scenario 1. High-throughput query and relational batching
- **Module.** Data loader or repository aggregator fetching parent orders with line items and customer profiles from an in-memory mock store tracking query call counts.
- **Stress axis.** Elimination of N+1 query loops (total query count bounded to $O(1)$ batches regardless of record count), deterministic cursor pagination, and strict type safety.
- **Pass invariant.** Inline assertions verify that fetching 50 orders executes at most 3 store queries.

### Scenario 2. Domain state machine and monetary invariants
- **Module.** Multi-currency ledger transfer and order payment state transition engine using integer minor units (cents).
- **Stress axis.** Illegal state transition rejection (`PAID` to `PENDING` throws typed domain error), zero floating-point arithmetic, atomic balance conservation, and immutability of input records.
- **Pass invariant.** Inline assertions verify exact minor-unit conservation across partial refunds and reject invalid state transitions.

### Scenario 3. Idempotent webhook ingestion and replay protection
- **Module.** Webhook event processor verifying HMAC-SHA256 signatures, enforcing timestamp drift windows (`<= 300s`), and deduplicating event IDs via an idempotency store.
- **Stress axis.** Constant-time signature comparison (`timingSafeEqual` or `hmac.compare_digest`), replay rejection, duplicate event short-circuiting, and structured error classification.
- **Pass invariant.** Inline assertions verify valid delivery, duplicate event idempotency, expired timestamp rejection, and tampered signature rejection.

## 4. Technical writing and prose archetypes (`writing` adapter)

Size budget is strictly under 900 words of self-contained Markdown (`.md`) audited by the pre-flight linter for zero banned unicode dashes, active voice, and structural scannability.

### Scenario 1. Concise CLI operational reference
- **Artifact.** Reference documentation for a database migration or container deployment CLI subcommand.
- **Stress axis.** Immediate command syntax in line 1, copy-pasteable POSIX/BSD-compatible shell flags, explicit exit-code table (`0`, `1`, `2`, `64`), and zero promotional filler.
- **Pass invariant.** Contains valid fenced shell examples and a complete exit-code Markdown table within 450 words.

### Scenario 2. Architecture decision record (ADR)
- **Artifact.** ADR evaluating synchronous PostgreSQL row locking versus asynchronous Kafka queue reservation under flash-sale contention.
- **Stress axis.** Explicit quantitative latency and throughput trade-offs, concrete failure modes for both options, steelmanned counter-arguments, and active-voice prose.
- **Pass invariant.** Covers Context, Decision, Quantitative Trade-offs, and Failure Consequences with zero hedging filler.

### Scenario 3. Incident post-mortem walkthrough
- **Artifact.** Root-cause analysis of a cascading connection-pool exhaustion outage triggered by an unindexed background job.
- **Stress axis.** Minute-by-minute UTC timeline metrics, direct mechanism attribution without passive-voice evasion, and verifiable preventative invariants.
- **Pass invariant.** Includes timestamped detection-to-mitigation metrics and concrete remediation checks.
