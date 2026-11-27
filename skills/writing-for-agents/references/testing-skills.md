# Testing skills

Treat every procedural skill as an unverified hypothesis until subagent runs confirm behavioral change. Build evaluations first, observe real failures without the skill, and write only the smallest instruction that stops each observed shortcut.

## When to test

Test skills that:
- Enforce strict workflow ordering, write gates, or pre-commit checks.
- Encode non-obvious conventions where default model behavior takes shortcuts.
- Require multi-step tool chains with mandatory intermediate verification.

Static lookup tables and pure reference catalogs do not require baseline subagent runs.

## Eval-first testing cycle

Run these four steps in sequence.

### 1. Baseline run (RED)

Execute a realistic project task with a fresh subagent while the candidate skill is absent:
- Record tool choices, shell commands, and exact failure points.
- Capture verbatim rationalizations used by the model when skipping checks or breaking invariants.

Completion criterion. A written baseline log records observed failure modes and verbatim model rationalizations.

### 2. Minimal drafting (GREEN)

Write only the rules required to close recorded baseline failures:
- Counter each observed rationalization directly with exact file paths, shell commands, and binary preconditions.
- Pair every negative prohibition with its immediate positive replacement.
- Omit speculative rules for unobserved edge cases and omit artificial urgency.

Completion criterion. Candidate `SKILL.md` addresses every recorded baseline failure without exceeding 250 lines.

### 3. Compliance verification (VERIFY GREEN)

Re-run the identical scenario with a fresh subagent while the candidate skill is loaded:
- Verify strict step ordering and write-target gate compliance.
- Confirm every required artifact and verification exit code appears in tool output.

Completion criterion. The loaded subagent finishes the scenario with zero skipped steps and passing verification exit codes.

### 4. Loophole closure (REFACTOR)

Inspect the compliance transcript for letter-of-the-law shortcuts:
- Add explicit counters only for observed loopholes.
- Delete instructions that produced zero measurable behavioral change.
- Re-run fresh subagents until compliance holds cleanly.

Completion criterion. Two consecutive fresh subagent runs complete with zero observed shortcuts.

## Designing test scenarios

Build every scenario from three components:
1. **Concrete context.** Supply real code, configs, and paths rather than toy puzzles.
2. **Competing incentives.** Include realistic pressure that makes shortcuts tempting, such as passing code without tests or pre-existing dirty files.
3. **Binary grading.** Define one mechanical pass condition, such as a verification command running before file mutation or an exact exit code.
