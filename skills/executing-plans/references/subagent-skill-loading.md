# Subagent skill loading and domain mapping

Mandatory procedures for mapping task domains to verified repository skills, injecting skill requirements into subagent prompts, and confirming compliance before edits begin.

## 1. Domain to skill mapping

Map each task domain to existing primary skills and verified reference files under `skills/`:

| Task domain | Mandatory primary skills | Verified reference files |
| --- | --- | --- |
| Automated testing and fixtures | `testing-patterns` | `references/frontend-patterns.md`, `references/backend-patterns.md`, `references/tdd-anti-patterns.md` |
| Frontend UI styling and components | `frontend-design`, `ui-motion` | `skills/frontend-design/references/workflow-and-redline.md`, `tokens-and-color.md`, `layout-and-responsive.md`, `component-mechanics.md`, `states-and-resilience.md`; `skills/ui-motion/references/high-frequency-and-tactile.md`, `components-and-orchestration.md` |
| Backend services, APIs, and domain logic | `codebase-design`, `security-audit` | `skills/codebase-design/references/deepening.md`; `skills/security-audit/references/attack-classes.md`, `web-protocol-and-auth.md` |
| Internationalization and locale formatting | `i18n` | `references/intl-language.md`, `references/intl-bidi.md`, `references/intl-date-and-time-format.md`, `references/intl-number-and-currency.md`, `references/text-expansion-resilience.md` |
| Security audits and auth boundaries | `security-audit` | `references/hunting.md`, `references/validation-and-reporting.md` |
| Code review and diff inspection | `code-review` | `references/architectural-lenses.md`, `references/code-reviewer-prompt.md`, `references/feedback-protocol.md` |
| Pull request descriptions | `pull-request` | `skills/pull-request/SKILL.md` |
| Documentation and technical prose | `unslop`, `technical-writing` | `skills/unslop/references/slop-patterns.md`, `skills/unslop/references/indonesian-patterns.md` |
| React and Next.js performance | `react` | `references/render-optimization.md`, `references/rules/async-parallel.md`, `references/rules/bundle-barrel-imports.md` |

## 2. Orchestrator delegation protocol

Execute this sequence before dispatching an implementer subagent:

1. Identify all applicable task domains from target files and behavioral requirements.
2. Resolve absolute paths inside active workspace roots (`skills/` or installed provider skill directories) and confirm referenced paths exist on disk.
3. Inject the `## Required Skill Ingestion` block into the subagent dispatch prompt.
4. Require the subagent to read those files directly on disk before reading or modifying application code.

## 3. Subagent compliance verification

Every implementer subagent executes this startup sequence:

1. Read each mandated `SKILL.md` and task-relevant `references/*.md` file directly from disk.
2. Report ingested skill names and active constraints (`<HARD-GATE>`, boundaries, invariants) in its opening step or receipt.
3. Only then inspect codebase files, run baseline tests, and apply minimal diffs.

If an implementer skips mandated skill ingestion, discard unapproved edits and re-dispatch with explicit disk paths.

## 4. Prompt injection template

Insert this block into the implementer dispatch prompt:

```markdown
## Required Skill Ingestion

Before reading codebase files or writing code, read these mandatory skills and reference files on disk:
- Skill: [absolute path to SKILL.md]
  References: [absolute paths to verified references/*.md]

State the ingested skills and active hard-gate constraints in your opening receipt before modifying files.
```
