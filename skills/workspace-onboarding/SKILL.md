---
name: workspace-onboarding
description: Use when starting a new conversation, initializing work on a project, or onboarding to an unfamiliar workspace. Don't use for single-file edits in established sessions with known runtime environments (use systematic-debugging or executing-plans), or creating persistent codebase documentation (use upsert-codebase-docs).
---

# Workspace onboarding

Inspect live manifests, runtime environment, and governing rules read-only before proposing fixes or modifying files.

<HARD-GATE>
Read-Only Boundary. Never create, modify, delete, stage, commit, migrate, install, or chmod files during workspace onboarding. Restrict onboarding shell commands strictly to read-only inspection; perform repository writes only after discovery finishes by transitioning cleanly to the task's governing skill.
</HARD-GATE>

## Modes

Select one onboarding mode before Step 1:
- **Full discovery mode (default).** Execute Steps 1 through 4 for greenfield or unfamiliar workspaces to discover stack, live DB config, and rule bindings.
- **Re-verification mode.** Execute Steps 1 through 4 to refresh live runtime, branch, and rule drift on an established workspace without rewriting codebase docs.

## Workflow

Follow these four steps in sequence.

### Step 1. Stack and environment discovery

Inspect manifests (`composer.json`, `package.json`, `pyproject.toml`, `Pipfile`, `requirements.txt`), live `.env` (falling back to `.env.example` strictly when `.env` is absent), live framework introspection (`php artisan db:show`, `php artisan env`), test overrides (`phpunit.xml` in-memory SQLite test-specific overrides), and any generated or monolithic source files exceeding 5,000 lines (recording existing symbol-query helpers before deep reads) to determine exact runtime version, framework, database engine, test runner, and linter. Never infer credentials or DB state without checking files or health commands directly.

Completion criterion. Runtime version, framework, database engine, test runner, and linter are recorded directly from live manifests, `.env`, or read-only CLI checks.

### Step 2. Rule discovery and binding

Bind `RULE_FILE` to the first existing path in this exact priority order (reporting lower-priority files as ignored, or recording `Rules: none` if absent):
1. `.agents/rules/AGENTS.md`
2. `.agents/skills/AGENTS.md`
3. `AGENTS.md`
4. `CODEBASE.md`
5. `CLAUDE.md`
6. `$HOME/.config/agents/AGENTS.md`

Adopt the bound rules immediately from turn 1. If prose rules conflict with live Step 1 manifests or database introspection, treat live runtime state as ground truth and note the doc drift.

Completion criterion. Single winning `RULE_FILE` is bound (or `Rules: none` logged) and any doc drift against Step 1 is explicitly noted.

### Step 3. Unslop baseline calibration

Apply punctuation and register discipline before emitting responses:
- Start directly with facts (zero greetings or padding like "Halo", "Tentu", "Siap").
- Ban em dashes, en dashes, and spaced hyphens acting as dashes; restrict colons strictly to introducing lists, tables, or code blocks.
- Defer to `unslop` vocabulary tables only when drafting formal docs, reviews, or multi-paragraph prose.

Completion criterion. Outbound response draft contains zero filler openers, zero banned dashes, and zero mid-sentence colons.

### Step 4. Onboarding synthesis line

Emit one concise synthesis bracket before moving immediately into the technical answer or next concrete inspection:

```text
[Stack: <framework> <version> | DB: <driver> | Tooling: <test_runner>, <linter> | Rules: <governing_file>]
```

Completion criterion. Exactly one dense status bracket is output, followed directly by substantive engineering work.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| WO-1 | Mutating onboarding | Edits files, installs deps, or runs migrations during discovery | Corrupts unfamiliar workspaces before rules load | Enforce read-only manifests and inspection commands only |
| WO-2 | Example config trust | Reads `.env.example` or `phpunit.xml` and ignores `.env` | Misidentifies test SQLite fixtures as production DB | Check live `.env` first and confirm via runtime introspection |
| WO-3 | Multi-rule blending | Loads multiple conflicting rule files instead of top match | Causes contradictory tone and path guardrails | Bind strictly the highest-priority path in `RULE_FILE` order |
| WO-4 | Stale doc worship | Trusts outdated `CODEBASE.md` over failing `package.json` checks | Bases fixes on phantom runtimes or wrong databases | Treat Step 1 live manifests and CLI output as ground truth |
| WO-5 | Greeting padding | Emits polite openers before the synthesis status line | Violates cold-start anti-slop baseline from turn 1 | Emit status bracket first and dive straight into evidence |
| WO-6 | Monolith read without lookup helper | Reads generated or monolithic files over 5,000 lines sequentially during discovery | Exhausts context budget and triggers premature compaction | Record or use a targeted symbol-query helper or `rg -n` slice before opening large files |

## Boundary isolation

Operate strictly read-only across the workspace. Leave source code, configs, `.env`, database state, and documentation files completely untouched during onboarding.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Manifest and runtime | Runtime, framework, test runner, and linter verified directly from disk or CLI |
| Env ground truth | Live `.env` and introspection checked before `.env.example` or test overrides |
| Single rule binding | First existing `RULE_FILE` loaded with conflicts resolved toward live runtime |
| Clean output start | Zero greetings, zero dashes, and one synthesis bracket before concrete work |
