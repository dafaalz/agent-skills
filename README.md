# Agent skills collection

A collection of 38 modular skills for AI agents. Each skill follows the open Agent Skills Specification (`agentskills.io`).

## Overview

Each skill packages an engineering procedure or design standard into an isolated directory with a `SKILL.md` entrypoint. These skills run across assistants such as Google Antigravity, Claude Code, and Cursor.

## Installation and usage

### Option 1. Global setup with symbolic links

To make these skills available across local sessions, link the `skills` directory to your agent configuration path.

For Google Antigravity:
```bash
ln -sfn /path/to/agent-skills/skills/* ~/.gemini/config/skills/
```

For Claude Code:
```bash
ln -sfn /path/to/agent-skills/skills/* ~/.claude/skills/
```

For generic agents:
```bash
ln -sfn /path/to/agent-skills/skills/* ~/.agents/skills/
```

### Option 2. Project-level installation

To install a skill in your active project, copy the skill directory into your project workspace:
```bash
mkdir -p .gemini/skills
cp -r /path/to/agent-skills/skills/<skill-name> .gemini/skills/
```

### Option 3. Direct agent prompt

To run a skill directly, give the skill path to your agent:
```text
Load and follow the workflow in skills/brainstorming/SKILL.md
```

## Skills catalog

This repository contains 38 skills:

| Skill | Purpose and trigger context |
|---|---|
| `agent-planning` | Write multi-task plans, define acceptance criteria across files, examine plan evidence, and respond to audit feedback. |
| `brainstorming` | Scope new features, explore architecture needs, plan refactors, or design greenfield components before you write code. |
| `code-review` | Review code changes, evaluate review feedback, push back against incorrect suggestions, or test review fixes. |
| `codebase-design` | Design module interfaces, evaluate abstraction depth, identify code seams, or turn shallow wrappers into deep modules. |
| `conventional-commit` | Create atomic git commits that follow Conventional Commits 1.0.0, stage selective hunks, or write commit messages. |
| `copy-web-design` | Reverse-engineer, deconstruct, benchmark, or replicate web designs, tokens, layout structures, and animations. |
| `council-review` | Orchestrate an adversarial review council of independent reviewer threads to stress-test designs, interactions, and accessibility. |
| `executing-plans` | Run written implementation plans batch by batch inline or task by task through delegated subagents. |
| `frontend-design` | Create, style, or restructure web interfaces, landing pages, design tokens, UI components, and responsive layouts. |
| `i18n` | Implement internationalization, localization, locale negotiation, date and number formats, ICU messages, and RTL layouts. |
| `laravel` | Build, modify, review, test, or debug Laravel applications, Eloquent queries, Artisan commands, and queue jobs. |
| `product-research-advisor` | Craft multi-wave product or service research interrogation prompts for external frontier web AI models, or audit 3-candidate verdicts. |
| `prototype` | Run isolated UI spikes, generate divergent component variants, or render interactive browser picker harnesses. |
| `pull-request` | Draft, review, or structure pull request descriptions with visual summaries, proof of tests, and merge-danger risk notes. |
| `react` | Profile and optimize React and Next.js performance, component waterfalls, bundle sizes, Server Actions, and re-renders. |
| `recursive-research` | Research a topic to expert depth, tier sources by reliability, and map state of the art before a spec or plan. |
| `reflect-to-skill` | Reflect on sessions, analyze failure modes or user corrections, and graft preventive rules into agent skills. |
| `review-a-skill` | Examine, benchmark, or compare agent skills against AgentSkills rules, structural contracts, and anti-slop standards. |
| `s13n` | Standardize inconsistent code patterns across a repository, resolve architectural divergence, or install linter guards. |
| `schema-migration` | Write, review, test, and run zero-downtime database migrations, column renames, table splits, and batched backfills. |
| `security-audit` | Examine codebases for security vulnerabilities, run threat models, review auth boundaries, and evaluate exploitability. |
| `skill-testing` | Benchmark, run paired tests, stress-test against golden references, and refine agent skills through blinded subagent runs. |
| `summarize` | Generate structured session summaries, document root causes, build evidence tables, and transfer session context. |
| `systematic-debugging` | Debug bugs, test failures, unexpected behavior, and performance regressions before you propose fixes. |
| `t3-operational-guardrail` | Orchestrate autonomous workflows, enforce contract boundaries, lock worktree units, and gate destructive actions behind approval. |
| `technical-writing` | Write or review human-facing documentation, RFCs, README files, PR descriptions, and technical guides. |
| `testing-patterns` | Write automated tests, create test fixtures, set up mocks or testcontainers, and build contract tests. |
| `ui-motion` | Design, build, or examine CSS transitions, WAAPI, FLIP morphs, View Transitions, gesture physics, and reduced-motion fallbacks. |
| `ui-ux-review` | Examine user interfaces, run UX heuristic critiques, evaluate WCAG 2.2 AA compliance, and diagnose layout defects. |
| `unslop` | Write technical replies, examine or rewrite prose and documentation, and remove AI slop in English or Indonesian. |
| `upsert-codebase-docs` | Create or update `AGENTS.md`, `CODEBASE.md`, and `GLOSSARY.md` files, or examine doc drift against git changes. |
| `verification-before-completion` | Require fresh command outputs, scoped lint results, and test runs before you claim work is complete. |
| `vibe-wise` | Design system architectures, model relational data, plan API boundaries, and learn while you build features. |
| `web-advisor-prompt` | Package sliced repo context into XML prompts, run fresh-context local reviews, and examine reviewer outputs against local files. |
| `wizard` | Generate self-contained interactive terminal scripts that guide humans through manual setup, credential tasks, or cutovers. |
| `workspace-onboarding` | Start work on a project, discover the active stack, and establish execution constraints. |
| `writing-for-agents` | Draft or edit agent instructions, `AGENTS.md`, `CLAUDE.md`, prompt runbooks, context pointers, design specs, and skill files. |
| `writing-plans` | Create phased implementation plans with test-first tasks from a design specification before you write code. |

## Verification

This repository includes automated linters and a verification shim to test every skill and code contract:

```bash
# Run the structural contract verification harness
python3 scripts/verify_skills.py --all

# Run the AST and linguistic linter
python3 skills/review-a-skill/scripts/lint_skill.py --all --strict
```

To test UI and motion code contracts, run the code linter:

```bash
python3 skills/review-a-skill/scripts/lint_code.py --all
```

For full test suites and contributor rules, see [`AGENTS.md`](./AGENTS.md), [`CODEBASE.md`](./CODEBASE.md), and [`USAGE.md`](./USAGE.md).

## Contributing

Follow these steps to contribute a new skill:
1. Create a directory inside `skills/<skill-name>/` with a kebab-case name.
2. Add a `SKILL.md` file with YAML frontmatter that contains `name` and `description`.
3. Put reference documentation inside `references/` and executable helper scripts inside `scripts/`.
4. Make sure that internal reference links point directly to local files.
5. To make sure all checks pass, run `python3 scripts/verify_skills.py --all`.
6. Push your changes. Then open a pull request.

## License

MIT
