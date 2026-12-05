---
name: technical-writing
description: Use when writing or reviewing human-facing documentation, RFCs, README files, PR descriptions, or technical guides. Don't use for drafting internal agent instructions, prompt runbooks, or skill documentation (use writing-for-agents).
---

# Technical writing

Write direct, verifiable technical documentation combining the four Diátaxis modes with ASD-STE100 Simplified Technical English precision rules grounded in live codebase symbols.

Follow three universal rules:
- Cut every word that performs no work.
- Prefer short everyday verbs ("use" over long Latinate equivalents, "help", "run") while keeping sentences natural over mechanical word swaps.
- Cite exact symbols, file paths, flags, and command names from disk instead of synonyms.

<HARD-GATE>
Write-Target Boundary. Declare `TW_RUN_ID` before Step 1 and store workflow artifacts under `$TW_RUN_DIR` (defaulting to `.agents/state/technical-writing/$TW_RUN_ID`). Write documentation edits strictly to target documentation files (`*.md`, `docs/`, `RFCs`, PR descriptions). Never alter application source code, API endpoint signatures, database schemas, or build configurations.
</HARD-GATE>

## Modes

Declare one operating mode before Step 1:
- **Author mode (default).** Run Steps 1 through 4 sequentially to draft new guides, tutorials, reference pages, or RFCs.
- **Review mode.** Audit existing documentation without modifying source docs by running Step 1, skipping Step 2 (the existing doc supplies the outline), running Step 3 and Step 4 to emit `$TW_RUN_DIR/audit-report.md`, and halting.

## Reference quick routing

| Documentation standard | Reference module | Load trigger |
|---|---|---|
| ASD-STE100 grammar and vocabulary | [references/asd-ste100-rules.md](references/asd-ste100-rules.md) | Load in Step 3 when enforcing sentence limits, noun clusters, modals, and vocabulary swaps |

## Workflow

Bind run-scoped state paths once before Step 1:

```zsh
TW_RUN_ID="${TW_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
TW_RUN_DIR="${TW_RUN_DIR:-.agents/state/technical-writing/$TW_RUN_ID}"
mkdir -p "$TW_RUN_DIR"
```

### Step 1. Diátaxis mode selection

Classify the document into one Diátaxis mode in `$TW_RUN_DIR/scope.json` (`target_file`, `diataxis_mode`, `operating_mode`):
- **Tutorial.** Action plus learning; teach through hands-on execution with visible expected stdout at every step.
- **How-to guide.** Action plus work; solve a concrete problem for an experienced reader without concept tutorials.
- **Reference.** Understanding plus work; state dry, systematic facts, flags, options, and error codes mirroring code structure.
- **Explanation.** Understanding plus learning; examine trade-offs, design rationale, and architectural constraints.

Link out to related modes instead of blending modes in one document.

Completion criterion. `$TW_RUN_DIR/scope.json` exists on disk as valid JSON with `target_file`, `diataxis_mode`, and `operating_mode`.

### Step 2. Outline and structure calibration (`Author` mode only)

Structure `$TW_RUN_DIR/outline.md` using Google Developer Style and paragraph bounds:
- Address the reader as "you" in present tense active voice, stating preconditions before commands ("To delete the index, run ...").
- Limit descriptive paragraphs to six sentences starting with a topic sentence, putting common paths before edge cases and omitting pre-announcements.
- Make task headings verb phrases and concept headings noun phrases, and include exact visible stdout or log lines in tutorials.

Completion criterion. `$TW_RUN_DIR/outline.md` exists in second-person imperative style with descriptive paragraphs at or below six sentences.

### Step 3. Precision bounds and syntactic disambiguation

Edit text against `references/asd-ste100-rules.md` and record boolean checks to `$TW_RUN_DIR/precision-check.json`:
- Enforce sentence limits (`<= 20` words for procedures, `<= 25` words for descriptions), one instruction per sentence, and noun clusters of at most three words.
- Restrict verbs to simple present, simple past, simple future with "will", imperative, and past participles as adjectives (ban "-ing" progressives and gerund nouns), and restrict modals strictly to "can", "will", and "must".
- Replace imprecise verbs (`check`/`verify`/`ensure` -> `make sure` or `examine`, `terminate` -> `stop`), place modifiers (`only`, `not`) directly beside targets, anchor every pronoun (`it`, `this`, `they`) unambiguously, ban slashes (`and/or` -> `a, b, or both`), ban `file(s)` parentheses, ban semicolons and decorative dashes, and restrict colons to lists, tables, and code blocks.
- Keep **WARNING** (irreversible loss or breach), **CAUTION** (degradation or failed build), and **NOTE** (non-hazardous facts without commands) directly before the relevant step, and verify all counts or directory trees via runnable commands.

Completion criterion. `$TW_RUN_DIR/precision-check.json` exists as valid JSON with every rule boolean set to `true`.

### Step 4. Codebase truth verification pass

Confirm every symbol, file path, flag, and count exists in the live repo, check markdown/linter compliance matching repo formatters, and write `$TW_RUN_DIR/verification.json` (`Review` mode emits `$TW_RUN_DIR/audit-report.md` and leaves target files untouched).

Completion criterion. `$TW_RUN_DIR/verification.json` exists with `linter_exit_code` (or `linter_status: uninstalled`) and `checklist_status: passed`.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| TW-1 | Blended Diátaxis modes | Mixes tutorial walkthroughs with deep architectural essays | Confuses learners and slows reference lookups | Lock one Diátaxis mode and link out to adjacent docs |
| TW-2 | Dense noun stacks | Chains four or more nouns like "system data input queue" | Creates parsing ambiguity for international readers | Break clusters above three nouns using prepositions |
| TW-3 | Unanchored pronouns | Uses "it" or "this" without one obvious antecedent noun | Causes execution mistakes across multi-step guides | Repeat the concrete noun whenever ambiguity exists |
| TW-4 | Missing preconditions | Hides required tokens, tools, or permissions mid-procedure | Fails user commands halfway through setup | State preconditions cleanly before the first action |
| TW-5 | Patronizing adverbs | Inserts "simply", "just", "easy", or "obviously" before steps | Alienates operators troubleshooting real failures | Delete filler adverbs and keep direct imperatives |
| TW-6 | Codebase drift | Documents renamed flags, phantom files, or stale tree counts | Breaks reader trust with non-reproducible commands | Verify paths on disk and provide the regenerating command |

## Boundary isolation

Modify strictly documentation files (`*.md`, `docs/`, `RFCs`) and `$TW_RUN_DIR/`. Keep application code, build configurations, database schemas, and API signatures untouched.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Mode separation | Single Diátaxis mode declared in `$TW_RUN_DIR/scope.json` with external mode links |
| Sentence and clusters | Procedural `<= 20` words, descriptive `<= 25` words, noun clusters `<= 3` words, `<= 6` sentences per paragraph |
| Verbs and modals | Only approved forms and `can`/`will`/`must`; zero `-ing` progressives or `should`/`may` |
| Safety and truth | `WARNING`/`CAUTION`/`NOTE` correctly tiered; every file path, flag, and count verified on disk |
| Punctuation and tone | Zero semicolons, zero slashes, zero dashes, zero condescending adverbs |
