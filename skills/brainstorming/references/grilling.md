# Grilling interview technique

Stress-test requirements and hidden assumptions through bounded frontier questioning mapped against a design tree.

## Core principles

- **Design tree representation.** Model technical choices as dependency trees where child decisions remain blocked until all parent decisions resolve.
- **Frontier rounds.** Ask every decision whose prerequisites are settled together in one numbered round with explicit trade-offs and a concrete recommendation. Wait for user answers before computing the next frontier.
- **Autonomous fact-finding.** Inspect files, configs, and git history directly before asking questions. Never ask the user for facts verifiable from the repository.
- **Hard 4-round cap (`BRA-5`).** Cap questioning strictly at 4 rounds. If decisions stay unresolved or the user delegates them after Round 4, lock concrete defaults under `## Assumptions` in `$BRA_RUN_DIR/context.md` and advance to approach selection.

## Question format

Format every round with numbered blocks and explicit recommendations:

```markdown
### Question 1. [Short descriptive title]

[Technical choice, constraints, or alternatives]

Recommended choice. [Concrete recommendation with technical rationale]

---

### Question 2. [Short descriptive title]

[Technical choice, constraints, or alternatives]

Recommended choice. [Concrete recommendation with technical rationale]
```

## Protocol workflow

1. Identify core scope and list unverified assumptions.
2. Inspect repository files and git history to settle discoverable facts autonomously.
3. Compute the active frontier of unresolved decisions whose prerequisites are known.
4. Present the numbered frontier round with recommendations and wait for user answers.
5. Update the design tree and repeat up to 4 rounds maximum.
6. Persist confirmed decisions under `## Requirements` and locked defaults under `## Assumptions` in `$BRA_RUN_DIR/context.md`.

## Completion criterion

Grilling terminates when the frontier is empty or Round 4 completes, and `$BRA_RUN_DIR/context.md` records all confirmed choices under `## Requirements` plus locked defaults under `## Assumptions`.
