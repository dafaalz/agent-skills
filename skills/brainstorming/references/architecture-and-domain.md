# Architecture scaling and domain modeling

Evaluate data growth, state lifecycle, domain boundaries, and ADR exclusion gates when comparing design options.

## 1. Data volume and pagination boundaries

| Anticipated record count | Architectural pattern | Avoid substituting |
|---|---|---|
| Fewer than 50 static items | Client-side sorting and filtering | Heavy server roundtrips for static dropdowns |
| 50 to 500 items | Server pagination with limit and offset params | Dumping full collections over the wire |
| Greater than 500 items | Server-side cursor pagination or indexed chunked queries | Client-side memory scans or unindexed table scans |

Enforce three query rules on paginated endpoints:
1. Push sorting, filtering, and pagination into indexed database queries.
2. Return pagination metadata (`total` or `has_more`, `limit`, and cursor or page pointer) alongside records.
3. Update interactive lists incrementally via scoped partial fetches without discarding surrounding view state.

## 2. State lifecycle and safe transformations

- **Optimistic rollback.** Revert local UI state immediately when a mutation request fails or returns an unauthorized status.
- **Server-side authorization.** Enforce authorization checks on every write and delete route; never treat client tokens or UI visibility as access control.
- **Cold reload rehydration.** Trace full-page reload recovery so persisted entities rehydrate from authoritative storage rather than transient memory.
- **Structural document parsing.** Never mutate nested structured documents (HTML, Markdown trees, ASTs) with brittle regexes; use dedicated structural parsers or append-only entries.

## 3. Domain alignment and ADR classification

- **Ubiquitous language.** Unify domain nouns, lifecycle verbs, and state transitions across database columns, API contracts, and code symbols. Record verified terms inside the active spec under `docs/specs/` instead of modifying repository root files during brainstorming.
- **Bounded contexts.** Split entities serving separate business workflows (such as checkout payment `Order` versus warehouse fulfillment `Order`) along explicit seams rather than overloading one model.
- **ADR versus Component Spec alignment.** Use the three objective triggers in `SKILL.md` (persistent schema or migration changes; public API, CLI, cross-service, or auth changes; external dependencies or core concurrency changes) as the primary gate for writing an ADR, corroborated when the choice is hard to reverse, non-obvious without historical context, or carries irreversible trade-offs.
- **Exclusion gate.** Write a transient Component Spec instead of an ADR for routine framework conventions, straightforward bug fixes, or changes governed strictly by existing linters and language idioms.
