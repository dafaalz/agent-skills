# Grafted rules for skill auditing

Load this catalog in Step 2, Benchmark mode, or when drafting drop-in rule patches. Rule IDs stay frozen for historical citation stability (`R10`, `R11`, `R12`, and `R18` were pruned or superseded as non-audit rules).

| ID | Rule | Mechanical requirement | Source |
|---|---|---|---|
| R7 | Write-target hard gate | Declare `<HARD-GATE>` before workflow steps and block mutations to production directories during audits | `brainstorming` |
| R8 | Sibling disambiguation | Name the overlapping sibling skill or concrete CLI tool inside every `Don't use for` frontmatter clause | AgentSkills spec |
| R9 | Deterministic artifact verification | Anchor every step completion criterion to a file path, command exit code, or commit hash instead of visual inspection | `conventional-commit`, `verification-before-completion` |
| R13 | Five-column anti-pattern schema | Format anti-pattern tables with exact columns `ID`, `Title`, `Pattern description`, `Why it fails`, and `Concrete fix` with non-empty cells and unique IDs | `review-a-skill` |
| R14 | Inverted critique order | State fatal flaws and boundary violations before any positive synthesis | `web-advisor-prompt` |
| R15 | Banned performative agreement | Omit praise and empty agreement; state `file.ext:line` and the concrete defect | `code-review` |
| R16 | Evidence-format rule | Back every closed or verified finding with raw `sed -n`, `git diff <sha> -- <path>`, or `grep -n` output; restrict `grep -c` to marker presence only | `review-a-skill` |
| R17 | Meta-claim scope rule | Partition aggregate compliance claims by structural pass count, content pass count, 1:1 diff evidence count, and batch scope | `review-a-skill` |
| R19 | Standards-drift detection | Re-scan every directory under `skills/*/` whenever validator thresholds or regex guards change, and record migrated skills in the validator commit message | `review-a-skill` |
