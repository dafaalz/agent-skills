---
name: summarize
description: Use when generating structured session execution summaries, documenting root causes, evidence tables, or transferring context between agent sessions. Don't use for human-facing documentation (use technical-writing) or pull request bodies (use pull-request).
---

# Summarize

Produce an accurate, structured record of session execution for human verification and zero-rediscovery handoffs between agent sessions.

<HARD-GATE>
Write-Target Boundary. Declare `SUM_RUN_ID` before Step 1 and write summary artifacts strictly under `$SUM_RUN_DIR` (defaulting to `.agents/state/summarize/$SUM_RUN_ID`) or the user-facing response. Summarization operates strictly read-only on code; never edit application source files, alter configs, or execute mutating commands while summarizing.
</HARD-GATE>

## Modes

Declare the active operating mode before Step 1:
- **Summary mode (default).** Run Steps 1 through 3 sequentially to distill verified diffs, commands, and gaps into `$SUM_RUN_DIR/session-summary.md`.
- **Incident and handoff mode.** Run Steps 1 through 4 sequentially to emit `$SUM_RUN_DIR/incident.json` alongside `$SUM_RUN_DIR/session-summary.md`.

## Integrity rule

Report strictly what was observed directly in this session:
- Check `git status --short`, `git diff --stat`, and `git log --oneline -n 5` before claiming any file modification (state explicitly if zero code changes occurred).
- State test passes only after inspecting raw stdout and exact exit codes directly, and record failed attempts, discarded paths, and unverified gaps plainly.

## Workflow

Bind run-scoped state paths once before Step 1:

```zsh
SUM_RUN_ID="${SUM_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
SUM_RUN_DIR="${SUM_RUN_DIR:-.agents/state/summarize/$SUM_RUN_ID}"
mkdir -p "$SUM_RUN_DIR"
```

### Step 1. State reconnaissance and evidence extraction

Run `git status --short`, `git diff --stat`, and `git log --oneline -n 5`, capture recorded command outputs, and write `$SUM_RUN_DIR/state-inventory.json` with `modified_files`, `created_files`, `deleted_files`, and `executed_commands`.

Completion criterion. `$SUM_RUN_DIR/state-inventory.json` passes `python3 -m json.tool` and reconciles cleanly with `git status --short`.

### Step 2. Synthesize actions and root causes

Draft the overview, chronological actions table (`#`, `Action`, `Target`, `Result`), and root-cause breakdown citing exact `file.ext:line` locations and raw test counts with zero omitted failures.

Completion criterion. Draft cites exact repository paths and verified command outputs with zero unverified claims.

### Step 3. Tabulate verification and gaps

Build the verification evidence table (`Check`, `Command`, `Result`) plus explicit unverified gaps and concrete next steps, and save the complete report to `$SUM_RUN_DIR/session-summary.md` (halt here in Summary mode).

Completion criterion. `$SUM_RUN_DIR/session-summary.md` exists on disk with exact exit codes and explicit gaps.

### Step 4. Context handoff assembly (`Incident and handoff` mode only)

Package current branch, entry point, exact verification command, open tasks, and cautions into `$SUM_RUN_DIR/incident.json` (`incident_trigger`, `root_cause`, `preventive_rule`, `handoff_block`).

Completion criterion. `$SUM_RUN_DIR/incident.json` exists on disk as valid JSON containing all four required handoff fields.

## Execution summary structure

Render these sections in order (explicitly note omission only when empty):
1. **Overview.** Two to three sentences opening directly with whether the goal succeeded and current repo state.
2. **Actions taken.** Markdown table with columns `#`, `Action`, `Target`, and `Result`.
3. **Issues and root causes.** Bullet entries with period-separated bold labels (**Symptom.**, **Root cause.**, **Evidence.**, **Fix.**, **Verification.**).
4. **Verification evidence table.** Markdown table with columns `Check`, `Command`, and `Result`.
5. **Known gaps and next steps.** Unverified code paths, failing edge cases, and concrete next commands.
6. **Agent handoff block.** Fenced summary block for incoming sessions:

```markdown
## Context handoff
**State** Completed feature implementation, pending PR creation.
**Branch** `feat/session-refresh`
**Entry point** `src/auth/session.ts`
**Verification command** `npm test && npm run build`
**Open tasks** Caller migration documented in next steps.
**Caution** Do not revert schema migration timestamp constraint.
```

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| SUM-1 | Ungrounded claims | Reports tests passing without reading raw stdout and exit codes | Passes broken commits to downstream sessions | Run commands and quote exact exit code and counts |
| SUM-2 | Narrative walls | Buries file diffs and checks inside long prose paragraphs | Loses critical handoff details under skimming | Tabulate actions and checks in Markdown tables |
| SUM-3 | Emotional spin | Writes hype adjectives instead of factual outcomes | Hides remaining defects and risk | State numeric results and unresolved gaps plainly |
| SUM-4 | Unanchored paths | Names modified files without full paths or line citations | Slows reviewer inspection | Format modified files as clickable paths with line ranges |
| SUM-5 | Concealed failure | Omits failed experiments or broken intermediate commands | Incoming agent repeats identical dead ends | Document failed attempts and root mechanisms |
| SUM-6 | Hollow handoff | Drops branch, entry point, or verification commands on handback | Wastes next session turns rediscovering state | Include exact `Context handoff` block in Step 4 |

## Boundary isolation

Operate strictly read-only against project code and configs, confining all disk writes exclusively to `$SUM_RUN_DIR/`.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Evidence grounded | `$SUM_RUN_DIR/state-inventory.json` matches `git status --short` and `git diff --stat` |
| Failure disclosure | Failed commands, discarded paths, and gaps listed explicitly |
| Structured tables | Actions and verification rendered as Markdown tables with clickable file links |
| Direct prose | Zero greetings, zero wrap-up fluff, zero dashes or mid-sentence colons |
| Handoff completeness | `incident.json` valid JSON when Incident and handoff mode runs |
