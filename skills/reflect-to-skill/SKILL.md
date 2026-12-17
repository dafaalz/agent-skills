---
name: reflect-to-skill
description: Use when reflecting on conversation sessions, analyzing failure modes, bugs, or user corrections, and grafting preventive rules into agent skills to prevent recurrence. Don't use for generic session summaries without skill updates (use summarize), application debugging (use systematic-debugging), or end-user docs (use technical-writing).
---

# Reflect to skill

Distill failures, regressions, and user corrections from completed sessions into concrete, permanent rules grafted into governing agent skills.

<HARD-GATE>
Write-Target Boundary. Declare `RTS_RUN_ID` before Step 1 and store all reflection artifacts under `$RTS_RUN_DIR` (defaulting to `.agents/state/reflect-to-skill/$RTS_RUN_ID`). In Audit mode, never modify tracked skill files. In Author mode, modify only `skills/<target>/SKILL.md` and `skills/<target>/references/*.md` after the user reviews `$RTS_RUN_DIR/diff.txt` and approves the graft. Never alter application source code, database schemas, or lockfiles. Snapshot every target file to `$RTS_RUN_DIR/<rel_flat>.before` with its `shasum -a 256` digest in `$RTS_RUN_DIR/manifest.json` before writing; roll back strictly via `cp` and removing only newly created files listed in `manifest.json`.
</HARD-GATE>

## Modes

Declare one operating mode before Step 1:
- **Author mode (default).** Execute Steps 1 through 4 sequentially to diagnose defects, draft diffs under `$RTS_RUN_DIR`, obtain user confirmation, and apply verified skill patches.
- **Audit mode.** Execute Steps 1 through 3 read-only, emitting `$RTS_RUN_DIR/proposed-patches.md` without modifying any tracked skill file.

## Reference quick routing

| Reflection phase | Reference module | Load trigger |
|---|---|---|
| Rule and anti-pattern templates | [references/grafting-recipes.md](references/grafting-recipes.md) | Load in Step 3 when drafting invariants, hard gates, or 5-column anti-pattern rows |

## Workflow

Bind run-scoped state paths and resolve `lint_skill.py` once before Step 1:

```zsh
RTS_RUN_ID="${RTS_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
RTS_RUN_DIR="${RTS_RUN_DIR:-.agents/state/reflect-to-skill/$RTS_RUN_ID}"
mkdir -p "$RTS_RUN_DIR"
for root in .agents/skills "$HOME/.agents/skills" "$HOME/.gemini/config/skills" "$HOME/.config/agents/skills" skills; do
  if [ -f "$root/review-a-skill/scripts/lint_skill.py" ]; then
    LINT_SCRIPT="$root/review-a-skill/scripts/lint_skill.py"
    break
  fi
done
```

### Step 1. Session failure extraction and evidence logging

Inspect conversation logs, user corrections, error traces, and diffs to isolate concrete defects:

1. Locate every user intervention, regression, or distorted output and capture the exact failing snippet.
2. When verifying a defect attributed to disk, check the live working tree first with `grep -Fn -- "$needle" "$path"` (passing `$needle` via single quotes or env var so `zsh` skips metacharacter expansion). Run `git log -S "$needle" --fixed-strings -- "$path"` only when the working tree does not match, and record `finding_id`, `string_searched`, `worktree_match`, `commit_hits`, and `verdict` (`worktree-defect`, `committed-defect`, or `paste-divergence`) in `$RTS_RUN_DIR/disambiguation.json`.
3. Classify every defect (`syntax-runtime`, `styling-rendering`, `execution-motion`, or `verification-gap`) and write structured incident entries to `$RTS_RUN_DIR/incident-log.json`.

Completion criterion. `python3 -m json.tool "$RTS_RUN_DIR/incident-log.json" >/dev/null && python3 -m json.tool "$RTS_RUN_DIR/disambiguation.json" >/dev/null` exits with status `0`.

### Step 2. Root cause mapping and skill routing

Discover active skills directly from disk rather than memory:

1. Enumerate live skill frontmatter via `head -n 6 skills/*/SKILL.md`.
2. Read candidate `SKILL.md` and `references/*.md` files from disk to pinpoint whether failure stemmed from a missing invariant, fuzzy completion criterion, script drift, or missing anti-pattern row.
3. Write `target_skill`, `target_files`, `target_section`, and `resolution_source` to `$RTS_RUN_DIR/target-resolution.json`; request explicit user confirmation whenever two or more skills overlap.

Completion criterion. `python3 -m json.tool "$RTS_RUN_DIR/target-resolution.json" >/dev/null` exits with status `0`.

### Step 3. Sharp rule synthesis

Draft preventive patches using `writing-for-agents`, `unslop`, and `references/grafting-recipes.md`:

1. Pair every negative prohibition with an immediate required positive action on the same line.
2. Format anti-pattern additions in the 5-column schema (`ID`, `Title`, `Pattern description`, `Why it fails`, `Concrete fix`) with zero pipe characters inside cells.
3. Anchor every rule to observable commands, exit codes, or canonical contracts, emitting zero decorative dashes, zero mid-sentence colons, and sentence case headings.
4. Keep every global skill graft stack-agnostic and reusable across repositories; route project-specific paths, symbols, or single-language idioms to repository `AGENTS.md` or `CODEBASE.md` instead.
5. Write all candidate patch snippets to `$RTS_RUN_DIR/proposed-patches.md`. Halt here in Audit mode.

Completion criterion. `$RTS_RUN_DIR/proposed-patches.md` exists on disk covering every diagnosed failure in `$RTS_RUN_DIR/incident-log.json`; in Audit mode `git diff --name-only` reports zero modified skill files.

### Step 4. Budget check, two-phase grafting, and verification (`Author` mode only)

Execute pre-image-checked propose, confirm, apply, and verify steps:

1. **Propose.** Verify every modified `SKILL.md` stays at most 250 lines (`<= 250`). Snapshot each target file to `$RTS_RUN_DIR/<rel_flat>.before`, log its `shasum -a 256` digest in `$RTS_RUN_DIR/manifest.json`, write the proposed file beside it, and capture the diff:
```zsh
diff -u "$before" "$proposed" > "$RTS_RUN_DIR/diff.txt"
diff_rc=$?
test "$diff_rc" -le 1
```

2. **Apply and verify.** After explicit user confirmation, verify live target `shasum -a 256` still matches `manifest.json`, atomically replace the target from `$proposed`, run `python3 "$LINT_SCRIPT" --strict "skills/$target"` against the live skill directory (never an isolated staging folder whose parent lacks sibling skills, rolling back immediately from `manifest.json` snapshot if exit status is non-zero) and `awk 'END{exit (NR>250)}' "skills/$target/SKILL.md"`, and record `lint_exit_code`, `line_count`, and snapshot paths in `$RTS_RUN_DIR/verification.json`.

Completion criterion. `python3 "$LINT_SCRIPT" --strict "skills/$target"` exits with status `0`, `awk 'END{exit (NR>250)}' "skills/$target/SKILL.md"` exits with status `0`, and `python3 -m json.tool "$RTS_RUN_DIR/verification.json" >/dev/null` exits with status `0`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| RTS-1 | Vague rule graft | Adds "Be more careful" without an observable trigger | Agent cannot enforce it and the defect recurs | Name exact prohibited action and required alternative |
| RTS-2 | Unbounded growth | Grafts rules without pruning until `SKILL.md` exceeds 250 lines | Bloats context and degrades adherence | Move extended catalogs and recipes into `references/` |
| RTS-3 | Redundant skill creation | Creates a new skill instead of hardening the governing skill | Fragments discovery and duplicates overlapping rules | Graft directly into the existing domain skill |
| RTS-4 | Unpaired prohibition | Writes "Never do X" without a permitted alternative | Stalls execution on legitimate edge cases | Pair every prohibition with a concrete positive action |
| RTS-5 | Heuristic routing | Picks a target skill by memory or keyword guess | Lands rules in the wrong skill where they stay unread | Scan `skills/*/SKILL.md` and confirm overlapping targets |
| RTS-6 | Unsandboxed mutation | Overwrites tracked skills without snapshot or diff approval | Corrupts governing skills across sessions | Enforce two-phase snapshot, `diff.txt`, confirm, and lint |
| RTS-7 | Validator conflict of interest | Edits `lint_skill.py` in the same commit as grafted rules | Masks invalid grafts behind a weakened validator | Separate validator edits into a decoupled commit per `AGENTS.md` |
| RTS-8 | Project-bound rule leak | Grafts project-specific paths, symbols, or single-language idioms into global skills | Pollutes global skills with narrow advice that misfires on other repositories and stacks | Generalize skill rules to be language-agnostic and route project-specific invariants to repo `AGENTS.md` or `CODEBASE.md` |
| RTS-9 | Handoff-only shallow reflection | Extracts incidents solely from the latest compacted summary or recent turns without scanning full conversation history, earlier user corrections, and git history | Misses recurring behavioral root causes and repeats previously rejected anti-patterns or edge-case cheatsheet bloat | Read full thread history and git commits before logging incidents, and distill only recurring cross-project behavioral classes into global skills while routing engine or repo specifics to `AGENTS.md` |

## Boundary isolation

Graft rules strictly inside skill directories (`skills/` or `.agents/skills/`). Never modify application source code, database migrations, or production tests during reflection, and preserve code fences and backticked syntax tokens verbatim.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Evidence grounded | `$RTS_RUN_DIR/incident-log.json` and `disambiguation.json` valid JSON |
| Routing verified | `$RTS_RUN_DIR/target-resolution.json` grounded in live `skills/*/SKILL.md` scan |
| Run-scoped patches | `$RTS_RUN_DIR/proposed-patches.md` and `$RTS_RUN_DIR/diff.txt` scoped under `$RTS_RUN_DIR` |
| Global scope | Every global skill graft is stack-agnostic; project-bound invariants route to repo `AGENTS.md` or `CODEBASE.md` |
| Budget maintained | Every modified `SKILL.md` passes `awk 'END{exit (NR>250)}'` (`<= 250`) |
| Strict lint gate | `lint_skill.py --strict` exits `0` with verified snapshot rollback in `manifest.json` |
