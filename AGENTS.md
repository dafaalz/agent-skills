# Agent Instructions (Agent Skills Repository)

## Project context
Agent skills repository containing 38 modular capabilities adhering to the AgentSkills specification.
Target environment runs on macOS Darwin, zsh 5.9, Python 3.12+ (local 3.15), Node 24+, BSD userland, and the Asia/Jakarta timezone.

## Documentation map
- `CODEBASE.md`, deep technical reference on architecture, directory layout, and validation contracts.
- `GLOSSARY.md`, canonical definitions for skill concepts, rubric dimensions, and linter rules.
- `skills/review-a-skill/SKILL.md`, audit rubric, anti-pattern rules, and evaluation workflow.

## Commands cheatsheet
```bash
python3 skills/review-a-skill/scripts/lint_skill.py --self-test    # Run linter fixture self-tests
python3 skills/review-a-skill/scripts/lint_skill.py --all --strict # Strict lint across all 38 skills
python3 skills/review-a-skill/scripts/lint_skill.py <skill-name>   # Lint a specific skill
python3 skills/review-a-skill/scripts/lint_code.py --self-test     # Run UI/motion code linter self-tests
python3 skills/review-a-skill/scripts/lint_code.py --all           # Lint code contracts across all skills
python3 scripts/verify_skills.py --all --strict                    # Run verification delegator shim
python3 -m unittest tests/test_consolidation.py                    # Verify 38-skill registry consolidation
python3 skills/unslop/tests/test_unslop.py                         # Run unslop unit tests
python3 skills/web-advisor-prompt/scripts/package_prompt.py --self-test       # Run prompt packager tests
python3 skills/web-advisor-prompt/scripts/audit_response.py --self-test       # Run advisor audit tests
python3 skills/product-research-advisor/scripts/validate_prompt.py --self-test # Run product research prompt validator tests
python3 skills/verification-before-completion/scripts/run_receipt.py --verify # Verify execution receipt
python3 skills/verification-before-completion/scripts/test_evasion.py         # Run receipt evasion suite
node --test skills/security-audit/scripts/validate-*.test.cjs                 # Run security-audit Node tests
node --test skills/ui-motion/fixtures/motion-behavior.test.ts skills/frontend-design/fixtures/theme-behavior.test.ts # Run UI fixture tests
python3 -m unittest tests/test_guardrail_behavioral.py                        # Local macOS-only guardrail suites
python3 -m unittest evals/graders/test_graders.py -v                          # Run offline eval grader and isolation unit tests
python3 evals/runners/run_eval.py list                                        # List fleet eval harness cases
python3 evals/runners/compare_ab.py <ctrl.json...> --vs <trmt.json...>        # Paired A/B McNemar and bootstrap comparator
```

## Critical rules (READ FIRST)
1. Maintain main `SKILL.md` length strictly at most 250 lines (`<= 250`); move extensive documentation into `references/`.
2. Format frontmatter descriptions with positive triggers (`Use when`), negative exclusions (`Don't use for`), and keep length at most 500 characters.
3. Keep anti-pattern tables strictly to the 5-column schema (`ID | Title | Pattern description | Why it fails | Concrete fix`) across all rows.
4. Separate Skill content edits (`skills/*/SKILL.md`, `skills/*/references/*.md`) from Validator and test edits (`skills/review-a-skill/scripts/`, `skills/*/tests/`, `tests/`, `scripts/verify_skills.py`, `.github/workflows/validate.yml`, `skills/*/fixtures/*.{test,spec}.{ts,js,cjs,mjs}`, and validator scripts) into decoupled commits to honor the Validator Independence Rule.
5. Pair every negative prohibition with an explicit positive alternative action.
6. Verify all changes through live terminal commands before declaring work complete.

## Non-default conventions
- Operational skills declare explicit `## Modes` before Step 1.
- Every skill includes `<HARD-GATE>` boundaries and `## Boundary isolation` sections.
- Completion criteria terminate on checkable binary artifacts, exit codes, or commit hashes.
- Prose adheres strictly to unslop guidelines (zero em dashes, zero en dashes, no mid-sentence colons, and direct verbs).

## Git workflow and definition of done
- Active working branch is `main`.
- Format commits following Conventional Commits 1.0.0 (`feat`, `fix`, `refactor`, `test`, `docs`, `chore`).
- Stage files selectively with `git add <file>`; never use `git commit -a` or `git add .`.
- Definition of Done:
  1. `python3 skills/review-a-skill/scripts/lint_skill.py --self-test` and `lint_code.py --self-test` exit 0.
  2. `python3 skills/review-a-skill/scripts/lint_skill.py --all --strict` and `lint_code.py --all` pass all targets with 0 errors and 0 warnings.
  3. Portable repository test suites pass (`tests/test_consolidation.py`, `skills/unslop/tests`, `skills/writing-for-agents/tests`, `skills/copy-web-design/scripts/test_skill.py`, `skills/ui-motion/scripts/verify_motion.py --self-test`, `skills/web-advisor-prompt/scripts/package_prompt.py --self-test`, `skills/web-advisor-prompt/scripts/audit_response.py --self-test`, `skills/product-research-advisor/scripts/validate_prompt.py --self-test`, `skills/verification-before-completion/scripts/test_evasion.py`, and the `node --test` suites), plus offline `evals/graders/test_graders.py` and `tests/test_guardrail_behavioral.py` on local macOS.
  4. `git diff` contains zero unintended file modifications or staged credentials.
