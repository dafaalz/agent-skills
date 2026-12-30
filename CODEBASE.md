# Agent Skills Codebase Reference

Deep factual reference for AI agents and developers. **Last verified on 2026-12-30.**
If you modify skills, validators, or schemas documented here, update this file in the same change.
Consult [`AGENTS.md`](./AGENTS.md) for working instructions and operational boundaries.

> If this file is older than 4 weeks, verify skills and linter rules against `skills/` and `skills/review-a-skill/scripts/lint_skill.py` before trusting it.

<!-- BEGIN AUTO GENERATED: STACK_MATRIX -->
| Layer | Technology | Details |
|---|---|---|
| Specification | AgentSkills Standard | Markdown SKILL.md files, strict 250-line budget |
| Language | Python 3.12+ (local 3.15), Node 24+, Bash | BSD userland, zsh 5.9 compatibility |
| Linter Engine | lint_skill.py, lint_code.py --all | AST/markdown token parser, R9/R13 enforcement, fail-closed code contract scanner |
| CI Gate | .github/workflows/validate.yml | Strict linters, Python/Node suites, path hygiene, and Validator Independence |
| Commit Policy | Conventional Commits 1.0.0 | Atomic commits, Validator Independence Rule |
<!-- END AUTO GENERATED: STACK_MATRIX -->

## Architecture data flow

Lifecycle of a skill invocation and verification pass:

```text
User Request / Task Instruction
  → Frontmatter Routing (Match "Use when", avoid "Don't use for")
  → Skill Entrypoint (skills/<name>/SKILL.md)
      → <HARD-GATE> verification (Enforce write boundaries before mutation)
      → Mode Declaration (Select deterministic mode branch)
      → Sequential Steps (Steps 1 to N, reading references/ as needed)
      → Step Termination (Binary completion criteria verification)
  → Automated Quality Gates
      → lint_skill.py --self-test (Verify fixture integrity)
      → lint_skill.py --all --strict (Contract, boundary, and punctuation audit)
      → git commit (Pre-commit hook enforces validator independence)
  → Verified State Artifact / Git Commit
```

## Annotated directory layout

```text
skills/
├── agent-planning/                # Multi-task execution planning and plan auditing
├── brainstorming/                 # Greenfield design and architectural exploration
├── code-review/                   # Dual-axis review and adversarial critique
├── conventional-commit/           # Atomic git commit generation and formatting
├── product-research-advisor/      # Multi-wave product and decision prompts for web models
├── review-a-skill/                # Quality audit engine and dimensional rubric
│   └── scripts/                   # Canonical linters (lint_skill.py, lint_code.py) and fixtures
├── unslop/                        # AI pattern stripper and register policy
│   └── scripts/unslop_rules.py    # Shared CommonMark fence stripping and hygiene rules
├── web-advisor-prompt/            # Frontier model packaging and ingestion audit
├── fixtures-env.d.ts              # Shared TypeScript declarations for UI fixtures
└── ...                            # 38 total modular domain skills
scripts/
├── verify_skills.py               # Delegator shim forwarding to lint_skill.py
└── webkit-smoke.mjs               # WebKit visual smoke capture harness
evals/                             # Isolated fleet failure eval harness (14 agent, 12 tool, 8 frontier, 5 holdout, 10 regression)
├── cases/                         # Core tool and agent eval suites
├── frontier/                      # High-signal behavioral frontier cases
├── holdout/                       # Frozen evaluation cases kept out of tuning loops
├── regression/                    # Coding mini-repos with post-run hidden tests
├── env/                           # Editable candidate instruction copies (system, GEMINI, AGENTS)
├── graders/                       # Deterministic checks, stream trace parser, and unit tests
├── runners/                       # Eval runner and paired A/B statistical comparator
└── tools/                         # Fleet conversation miner
tests/                             # Cross-skill consolidation and behavioral suites
docs/                              # Architecture decision records and benchmark reports
.github/workflows/validate.yml     # CI validation workflow and per-commit independence gate
USAGE.md                           # Human-facing installation and usage guide
.agents/
└── state/                         # Transient execution state per skill workflow
```

<!-- BEGIN AUTO GENERATED: DATABASE_SCHEMA -->
## Specification source of truth and introspection

Schema source of truth:
- Canonical Skill schema, `skills/review-a-skill/SKILL.md` (Dimensional evaluation rubric)
- Canonical Skill Linter, `skills/review-a-skill/scripts/lint_skill.py`
- Code Contract Linter, `skills/review-a-skill/scripts/lint_code.py`
- CI Validation Workflow, `.github/workflows/validate.yml`
- Pre-commit Hook, `skills/review-a-skill/scripts/pre-commit-check.sh`
- UI Craft Anti-Slop Registry, `anti-slop-rules.yaml` (`frontend-design`, `ui-ux-review`, `ui-motion`)
- Prose Anti-Slop Rules, `skills/unslop/SKILL.md`

Introspection commands:
- Lint all skills, `python3 skills/review-a-skill/scripts/lint_skill.py --all --strict`
- Lint code contracts, `python3 skills/review-a-skill/scripts/lint_code.py --all`
- Output JSON metrics, `python3 skills/review-a-skill/scripts/lint_skill.py --all --json`
- Inspect line counts, `wc -l skills/*/SKILL.md`
- Run eval grader tests, `python3 -m unittest evals/graders/test_graders.py -v`
- List eval harness cases, `python3 evals/runners/run_eval.py list`
<!-- END AUTO GENERATED: DATABASE_SCHEMA -->

<!-- BEGIN AUTO GENERATED: ROUTING_MATRIX -->
## Routing entrypoints and dispatch index

Skill entrypoints:
- Skill catalog, `skills/*/SKILL.md`
- Active 38-skill registry, `tests/test_consolidation.py` (`EXPECTED_SKILLS`); `scripts/verify_skills.py` is a pass-through delegator shim forwarding to `lint_skill.py`

Discovery commands:
- List all active skills, `ls -d skills/*/`
- Check skill frontmatter, `head -n 5 skills/*/SKILL.md`
<!-- END AUTO GENERATED: ROUTING_MATRIX -->
