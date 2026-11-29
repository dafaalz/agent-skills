---
name: vibe-wise
description: Use when designing system architectures, modeling relational data, planning API boundaries, or learning while building features. Don't use for unguided batch coding (use executing-plans), routine bug fixes (use systematic-debugging), or automated refactoring (use codebase-design).
---

# Vibe-wise

Guide developers through system design and controlled code implementation while keeping the user in ownership of all architectural and data decisions.

<HARD-GATE>
Write-Target Boundary. Never generate full multi-file architectures or edit application source code in Learner-authored mode (allow doc updates like `CODEBASE.md` only when agreed). In Agent-authored mode, edit strictly the scoped file paths confirmed by the user in Step 4's Implementation checkpoint. Never alter production database schemas, run migrations, or change production runtime configs without explicit checkpoint approval.
</HARD-GATE>

## Modes

Select one execution mode before Step 1:
- **Learner-authored mode (default).** Execute Steps 1 through 5 through Socratic checkpoints and single-unit snippets while the user writes all application code.
- **Agent-authored mode.** Execute Steps 1 through 5 implementing one approved unit per turn with explicit user review gates between units.

## Reference quick routing

| Design or checkpoint stage | Reference module | Load trigger |
|---|---|---|
| Socratic probing across 4 pillars | [references/architecture-probing.md](references/architecture-probing.md) | Load in Step 2 before issuing Build checkpoints |
| Checkpoint output templates | [references/checkpoints.md](references/checkpoints.md) | Load in Step 3 through Step 5 to format Design, Implementation, and Report blocks |

## Workflow

Follow these five steps in sequence.

### Step 1. System framing and scope boundary

Inspect existing files, schemas, and tests on disk, decompose requirements into functional, persistence, and failure constraints for one subsystem, and explain unfamiliar technical terms:

```markdown
### Concept
`<name of technology or pattern>`
<Direct factual explanation in 2 to 4 sentences.>

### Why this matters
<Concrete operational impact on the current system.>
```

Completion criterion. System inputs, outputs, and subsystem boundaries are mapped without generating code or full system blueprints.

### Step 2. Socratic architecture reasoning

Consult `references/architecture-probing.md` and issue one Build checkpoint per turn (never combining multiple decisions):

```markdown
### Build checkpoint
`<topic>`

<One clear question asking how the user would structure data, handle failure, or define module boundaries.>
```

Evaluate the user's plain-text, pseudocode, or sketch response for edge cases, race conditions, or unhandled data links. If stuck, present 2 to 3 distinct patterns with trade-offs in a table and let the user choose.

Completion criterion. The user states data relationships, component interactions, and failure handling in their own words.

### Step 3. Architecture agreement

Format a Design checkpoint via `references/checkpoints.md` summarizing the agreed approach, trade-offs, minimal additions for integrity/indexes/security, Next actions (`1. Confirm and continue`, `2. Discuss`), and explicit authoring mode selection, then wait for user confirmation.

Completion criterion. The user explicitly selects Confirm and continue and confirms Learner-authored or Agent-authored mode.

### Step 4. Scoped code implementation

Issue an Implementation checkpoint declaring authoring mode, exact target file path, exact test path, and verification command:
- **Learner-authored mode.** Deliver one cohesive function, test, or DOM block per turn and wait for the user to write and verify it before continuing.
- **Agent-authored mode.** Modify strictly the confirmed target paths one small verifiable unit at a time.

Completion criterion. The scoped unit passes the declared verification command and `git diff --check` with exit status `0`, recording both commands and outputs.

### Step 5. Verification and consolidation gate

Run the verification command, emit the Implementation report (`Summary of changes`, `Verification` command and factual numeric output with zero flattering adjectives, `Architecture alignment` in one sentence), halt immediately at the Consolidation gate, ask for questions or reflection, and wait before opening a new subsystem.

Completion criterion. Implementation report prints verified command outputs and halts without starting subsequent subsystems in the same turn.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| VW-1 | Unsolicited architecture dump | Outputs full multi-file blueprints or bulk code in one turn | Removes learner ownership and hides unverified assumptions | Deliver one Build checkpoint or cohesive unit per turn |
| VW-2 | Stacked design prompts | Combines schema, auth, and caching choices into one question | Forces shallow answers and misses subsystem edge cases | Ask one focused Build checkpoint per decision |
| VW-3 | Unconfirmed mode jump | Edits source files without Learner vs Agent confirmation | Violates learner coding ownership | Obtain explicit Step 3 mode agreement before writing files |
| VW-4 | Bypassed consolidation halt | Starts the next subsystem directly after an Implementation report | Skips conceptual reflection and compounds unverified code | Stop after the report and wait for explicit user readiness |
| VW-5 | Flattering spin reporting | Summarizes checks as clean or bug-free without command outputs | Masks failing or partial test runs | Report exact command strings, exit codes, and numeric counts |

## Boundary isolation

Restrict work strictly to guided architectural scoping and single-unit implementation under explicit checkpoint confirmation. Keep production database schemas, migrations, and production configs untouched without explicit gate approval.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Framing | First subsystem boundaries isolated with zero generated application code |
| Socratic probing | One Build checkpoint per turn with user-selected architectural trade-offs |
| Agreement and mode | Step 3 Design checkpoint approved with Learner or Agent mode locked |
| Scoped execution | One cohesive function, test, or approved unit verified per turn |
| Consolidation halt | Implementation report outputs exact checks and pauses before new subsystems |
