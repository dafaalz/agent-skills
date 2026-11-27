# AgentSkills specification and authoring standards

Single canonical reference combining the AgentSkills schema, invocation mechanics, Anthropic degrees-of-freedom rules, and Google plus Gemini 4 authoring standards.

## 1. Directory layout and discovery roots

Place `SKILL.md` directly inside `<skill-name>/`, matching the frontmatter `name` byte for byte. Store executable helpers in `scripts/`, on-demand manuals in `references/`, static templates in `assets/`, and offline calibration fixtures in `examples/`.

Discovery resolves workspace overrides before global roots:

| Priority | Root path | Scope |
|---|---|---|
| 1 | `.agents/skills/<skill-name>/` | Universal workspace override |
| 2 | `.claude/skills/<skill-name>/` | Claude workspace root |
| 3 | `~/.agents/skills/<skill-name>/` | Universal user global root |
| 4 | `~/.gemini/config/skills/<skill-name>/` | Antigravity and Gemini global root |
| 5 | Application bundle mounts | Read-only built-in skills |

## 2. Frontmatter schema and routing

Enclose YAML frontmatter between `---` lines at line 1 of `SKILL.md`:

```yaml
---
name: pdf-form-filler
description: Use when parsing PDF templates, extracting form fields, or populating dynamic PDF documents. Don't use for raw OCR on scanned images (run tesseract directly) or plain text edits.
compatibility: Requires python >= 3.10 and poppler-utils
license: Apache-2.0
allowed-tools: run_command view_file
---
```

| Field | Requirement | Contract |
| --- | --- | --- |
| `name` | Required | 1 to 64 chars, lowercase alphanumeric and single hyphens, matching parent folder |
| `description` | Required | Third-person routing filter; opens with `Use when`, includes `Don't use for` naming overlapping sibling skills or CLI tools, omits internal workflow summaries, stays at most 500 chars (`<= 500`, stricter than the 1024 upstream ceiling) |
| `compatibility` | Optional | At most 500 chars listing OS, runtime, binary, or network prerequisites |
| `license` | Optional | SPDX identifier or relative license file path |
| `metadata` | Optional | Arbitrary key-value map (`version`, `author`, `repository`) |
| `allowed-tools` | Optional | Space-separated least-privilege tool allowlist |
| `disable-model-invocation` | Optional | Set `true` for user-invoked skills hidden from autonomous startup discovery |

## 3. Progressive disclosure and invocation modes

Manage context across three lifecycle layers:

1. **Layer 1 startup catalog.** Only `name` and `description` load at startup (~50 to 100 tokens per skill).
2. **Layer 2 skill activation.** Matching triggers load `SKILL.md`. Enforce `<= 250` lines to preserve room for codebase files and tool outputs.
3. **Layer 3 on-demand resources.** Read `references/` or execute `scripts/` only when explicit load triggers fire. Keep all reference links one hop from `SKILL.md`; never chain `SKILL.md` to `ref-a.md` to `ref-b.md`.

Choose invocation mode by caller pattern:

* **Model-invoked (default).** Omit `disable-model-invocation` when agents or sibling skills must discover the skill autonomously.
* **User-invoked.** Set `disable-model-invocation: true` when only explicit human commands trigger the skill, cutting startup context cost to zero.
* **Router skill.** When manual user-invoked skills proliferate, group discovery into one user-invoked router skill that maps tasks to target commands.

## 4. Degrees of freedom and script discipline

Match instruction rigidity to operation fragility:

* **High freedom (text heuristics).** Use for open design, reviews, or multi-solution analysis where context dictates trade-offs.
* **Medium freedom (parameterized templates).** Use for specs, reports, or structured envelopes where schemas stay fixed while values vary.
* **Low freedom (deterministic scripts).** Offload mechanical validation, regex hygiene, and fragile transforms to executable files in `scripts/`.

Apply three execution rules to `scripts/`:

* **Run instead of read.** Instruct agents to execute `scripts/` and inspect stdout, stderr, and exit codes rather than reading script source into context unless debugging the script.
* **Solve instead of punt.** Handle expected failure conditions explicitly inside scripts with clear error messages, pinned dependencies, and justified constants instead of leaving runtime recovery to guesswork.
* **Use POSIX paths.** Always write forward slashes (`scripts/check.sh`) and target host-compatible userland flags; never embed Windows backslash paths or unguarded GNU-only flags on macOS BSD userland.

## 5. Gemini 4 and cross-model authoring rules

Frontier models including Gemini 4 Hydrogen and Neon share a 1M token pool across input context, internal thinking (`low`, `medium`, `high`, `xhigh`), and output. Verbose manuals, duplicated constraints, and unpaired bans waste thinking tokens and degrade adherence:

* **Assume baseline competence.** Omit textbook explanations of common languages, formats, or libraries; document only project invariants, lookup tables, and deterministic commands.
* **Separate boundaries cleanly.** Use explicit Markdown headings or XML blocks (`<HARD-GATE>`) and place task-specific instructions after large reference blocks.
* **Eliminate artificial pressure.** Omit emotional coercion, flattery, or simulated urgency; modern reasoning models perform worse under synthetic stress.
* **Ground against tool output.** Require stating missing data directly rather than fabricating metrics, paths, or behavior.
* **Avoid duplicate or conflicting rules.** State each budget, threshold, and naming rule in one canonical place using active voice, sentence case headings, zero decorative dashes, and zero mid-sentence colons.
