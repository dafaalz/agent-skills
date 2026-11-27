---
name: writing-for-agents
description: Use when drafting or editing agent instructions, AGENTS.md, CLAUDE.md, prompt runbooks, skill files, context pointers, design specs, or phased implementation plans. Don't use for reviewing or benchmarking skills (use review-a-skill), live A/B subagent benchmarks (use skill-testing), general technical writing (use technical-writing), or human marketing copy (author copy directly).
---

# Writing for agents

Author concise, deterministic instructions that agents execute without guessing. This skill governs structure, progressive disclosure, and completion contracts across skills, `AGENTS.md`, `CLAUDE.md`, runbooks, specs, and plans; defer prose and punctuation cleanup to `unslop`.

<HARD-GATE>
Write-Target Boundary. Write only to `$WFA_RUN_DIR` (defaulting to `.agents/state/writing-for-agents/$WFA_RUN_ID`) and the instruction or documentation files explicitly targeted by the user. Never modify application source code, test suites, database schemas, or package lockfiles.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Author mode (default).** Draft or edit `$WFA_TARGET` in place across Steps 1 through 3 with zero intermediate scratch files under `$WFA_RUN_DIR`.
- **Audit mode.** Review `$WFA_TARGET` read-only across Steps 1 through 3, emitting `$WFA_RUN_DIR/audit-report.md` without modifying `$WFA_TARGET`.

## Reference quick routing

Load reference manuals strictly on demand:

| Target scope | Reference module | Load trigger |
|---|---|---|
| Schema, Gemini 4, and authoring rules | [references/spec-and-standards.md](references/spec-and-standards.md) | Load when authoring or auditing skill files, frontmatter, invocation modes, or prompt structure |
| Subagent TDD skill verification | [references/testing-skills.md](references/testing-skills.md) | Load when testing procedural skills against baseline subagent runs |

## Workflow

Bind deterministic paths once before Step 1 and keep the same `WFA_RUN_ID` across all steps:

```zsh
WFA_TARGET="${WFA_TARGET:-}"
WFA_SKILL_DIR="${WFA_SKILL_DIR:-}"
WFA_LINE_BUDGET="${WFA_LINE_BUDGET:-250}"
WFA_RUN_ID="${WFA_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
WFA_RUN_DIR="${WFA_RUN_DIR:-.agents/state/writing-for-agents/$WFA_RUN_ID}"
for root in .agents/skills "$HOME/.agents/skills" "$HOME/.gemini/config/skills" "$HOME/.config/agents/skills" skills; do
  if [ -f "$root/review-a-skill/scripts/lint_skill.py" ]; then
    LINT_SCRIPT="$root/review-a-skill/scripts/lint_skill.py"
    break
  fi
done
```

### Step 1. Scope target, tiers, and standards

Classify the target and lock its progressive-disclosure layout before writing:

1. Classify `$WFA_TARGET` as always-loaded (`AGENTS.md`, `CLAUDE.md`, system prompt) or on-demand (`SKILL.md`, `references/*.md`).
2. Assign every section to one tier per `W2` (Primary sequential workflow in `SKILL.md` at most 250 lines, Secondary on-demand tables, Tertiary manuals over 100 lines in `references/` behind one-hop triggers).
3. Load `references/spec-and-standards.md` for skill files, frontmatter routing, or cross-model prompt structure.
4. In `Audit` mode, run `mkdir -p "$WFA_RUN_DIR"` and leave `$WFA_TARGET` read-only.

Completion criterion. `test -n "$WFA_TARGET"` exits with status `0`, target tier layout is locked, and `Author` mode writes zero scratch files under `$WFA_RUN_DIR`.

### Step 2. Draft or audit the document

Apply `W1` through `W5` and `references/spec-and-standards.md`:

1. Open operational documents with `<HARD-GATE>` boundaries, explicit `## Modes` before Step 1, and a one-hop `## Reference quick routing` table.
2. Close every numbered step with a binary, exhaustive `Completion criterion.` anchored to a file path, command exit code, or commit hash (`W3`).
3. Use compact leading words already grounded in model pre-training (`tracer`, `probe`, `baseline`, `invariant`, `audit`, `red`) and pair every hard prohibition with its required positive action on the same line (`W4`).
4. State exact files, commands, schemas, and mechanisms instead of subjective adjectives; inspect repo manifests or CLI help at runtime instead of copying volatile layouts (`W5`).
5. In `Audit` mode, write every structural defect with `file.ext:line` citations and concrete fixes to `$WFA_RUN_DIR/audit-report.md`.

Completion criterion. In `Author` mode, `$WFA_TARGET` exists on disk with every operational step closed by a binary completion criterion. In `Audit` mode, `$WFA_RUN_DIR/audit-report.md` exists on disk with `file.ext:line` citations and `$WFA_TARGET` remains unmodified.

### Step 3. Verify structure, budget, and prose

Run mechanical checks and fix every failing row in `## Quick audit checklist`:

1. Apply `unslop` prose rules (zero banned puffery, zero em or en or spaced-hyphen dashes, colons only before lists, tables, or code, sentence case headings).
2. Delete lines that do not change agent behavior (`W5`).
3. For skills, set `WFA_SKILL_DIR` to the root directory containing `SKILL.md` and run `python3 "$LINT_SCRIPT" "$WFA_SKILL_DIR"`. For non-skill files, enforce the line ceiling with `awk -v max="$WFA_LINE_BUDGET" 'END{exit (NR>max)}' "$WFA_TARGET"`.

Completion criterion. `python3 "$LINT_SCRIPT" "$WFA_SKILL_DIR"` exits with status `0` for skill targets, or `awk -v max="$WFA_LINE_BUDGET" 'END{exit (NR>max)}' "$WFA_TARGET"` exits with status `0` for non-skill targets.

## Core rules

* **W1 Context load and pointers.** Always-loaded files spend context tokens on every turn; pointers spend a small fixed token cost while hiding bulk behind on-demand loads. Inline rules needed on every branch, move branch-specific material behind one-hop pointers with explicit load triggers, and keep one trigger per branch.
* **W2 Tiers and splitting.** Keep primary sequential steps in `SKILL.md` (`<= 250` lines), secondary lookup tables on demand, and tertiary manuals over 100 lines in `references/`. Split by sequence when agents skip ahead across steps; split by invocation only when independent discovery justifies permanent frontmatter tokens.
* **W3 Binary completion criteria.** Every step terminates on a verifiable, binary, exhaustive check anchored to an artifact path, exit code, or commit hash. Reject fuzzy assertions (`ensure`, `should`, `looks good`) and require inspection of every modified target.
* **W4 Leading words and positive framing.** Replace multi-sentence definitions with precise pre-trained terms (`invariant`, `baseline`, `red`, `audit`). Write positive instructions first; whenever a negative ban guards a hard invariant, pair it immediately with the required positive action.
* **W5 Anti-slop density.** Agents mirror the density of the instructions they read. State each rule once, cut no-op advice that restates default frontier-model knowledge, and remove dead lines that do not alter execution.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| WFA-1 | Vague adjectives | Instructs agent to "Make it robust" or "Ensure quality" | Agent hallucinates arbitrary checks | Specify exact invariant or assertion |
| WFA-2 | Deep conditionals | Nests if-else logic 4+ levels deep in narrative prose | Instruction drift and skipped branches | Flatten into a decision table |
| WFA-3 | Prose walls | Packs dense operational instructions into uninterrupted paragraphs | Agent drops secondary constraints | Split into bulleted constraints |
| WFA-4 | Fuzzy exit | Uses subjective exit condition like "Ensure it looks right" | Premature termination without verification | Anchor to exit code or file existence |
| WFA-5 | Passive voice | Writes "changes should be applied" without actor | Ambiguous responsibility for actions | Use direct imperative verbs |
| WFA-6 | Runbook creep | Inlines exhaustive reference catalogs into main runbook | Context budget blowout | Move reference manuals to `references/` |

## Boundary isolation

Apply structure and prose rules strictly to human-authored instruction prose. Leave fenced code blocks, inline code, YAML frontmatter syntax, JSON, SQL, shell commands, file paths, directory trees, and intentional quoted slop examples byte for byte unchanged.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Frontmatter | 1 to 64 char kebab-case `name` matching folder; `description` starts with `Use when`, includes `Don't use for`, at most 500 chars |
| Hierarchy | Primary steps, secondary rules, and one-hop tertiary `references/` cleanly separated |
| Context budget | Main `SKILL.md` at most 250 lines (`<= 250`); deep manuals over 100 lines in `references/` |
| Completion criteria | Every numbered step ends on a binary artifact or exit-code criterion |
| Anti-patterns | Five-column schema (`ID`, `Title`, `Pattern description`, `Why it fails`, `Concrete fix`) with stable IDs |
| Verification | `lint_skill.py` or `awk` line ceiling exits `0` with zero prose hygiene defects |
