---
name: i18n
description: Use when implementing internationalization, localization, locale negotiation, date or number formatting, ICU messages, RTL and BiDi layouts, or text expansion resilience. Don't use for CSS styling (use frontend-design), UX copy review (use ui-ux-review), animation choreography (use ui-motion), React profiling (use react), or multi-task execution plans (use agent-planning).
---

# Internationalization (i18n)

Audit and implement locale-safe internationalization across language negotiation, formatting, ICU plurals, BiDi layout, collation, Unicode text processing, catalogs, and QA gates.

<HARD-GATE>
Write-Target Boundary. Declare `I18N_RUN_ID` before Step 1 and store audit artifacts under `$I18N_RUN_DIR` (defaulting to `.agents/state/i18n/$I18N_RUN_ID`). In Audit mode, never modify tracked repository files. In Implementation mode, edit only user-facing copy, translation catalogs, formatting helpers, and layout styles. Never rename database columns, internal event payloads, API route identifiers, config keys, or shell scripts.
</HARD-GATE>

## Modes

Declare the operating mode before Step 1:
- **Implementation mode (default).** Execute Steps 1 through 4 sequentially to scope, audit, localize, and verify the codebase.
- **Audit mode (`/i18n audit only`).** Execute Steps 1 and 2 read-only, emit `$I18N_RUN_DIR/audit-report.md`, and halt without editing repository files.

## Scope contract

Parse explicit language or domain narrowing before touching files:

| Request | Languages in scope | Domains in scope |
|---|---|---|
| Bare `/i18n` | Detect from project; ask if ambiguous | All ten modules |
| `/i18n languages en, es` | `en`, `es` only | All ten modules |
| `/i18n dates only` | Current project set | `intl-date-and-time-format.md` only |
| `/i18n add Arabic` | Existing plus `ar` | All ten modules, RTL and BiDi prioritized |
| `/i18n audit only` | Detect from project | All ten modules, read-only audit report |

Enforce three scoping rules:
1. Narrowing languages restricts configuration only; still write logical CSS, explicit-locale formatters, and ICU messages so future locales require config only.
2. Narrowing domains never excuses breaking sibling domains; log out-of-scope defects in `$I18N_RUN_DIR/audit-report.md` without modifying them.
3. Ask the user to confirm target languages when repository inspection leaves them ambiguous.

## Reference quick routing

Load only the modules matching the resolved scope in Step 1:

| Domain | Reference module | Load trigger |
|---|---|---|
| Language and negotiation | [references/intl-language.md](references/intl-language.md) | Load for BCP 47 tags, locale negotiation, fallback chains, and `lang` attributes |
| Dates and times | [references/intl-date-and-time-format.md](references/intl-date-and-time-format.md) | Load when timestamps, calendars, or time zones are stored, parsed, or rendered |
| Numbers and currencies | [references/intl-number-and-currency.md](references/intl-number-and-currency.md) | Load when currency, units, percentages, or numeric inputs are formatted or parsed |
| Bidirectional and RTL | [references/intl-bidi.md](references/intl-bidi.md) | Load when RTL locales are in scope or physical CSS directions exist |
| Text expansion resilience | [references/text-expansion-resilience.md](references/text-expansion-resilience.md) | Load when auditing or hardening containers against 30% to 50% translation expansion |
| Pluralization and ICU | [references/intl-pluralization.md](references/intl-pluralization.md) | Load when strings interpolate counts, gender, or ordinals |
| Collation and sorting | [references/intl-collation-and-sorting.md](references/intl-collation-and-sorting.md) | Load when user-facing lists are sorted, searched, or deduplicated |
| Unicode text processing | [references/intl-text-processing.md](references/intl-text-processing.md) | Load when strings are truncated, sliced, normalized, or case-folded |
| Content and catalogs | [references/intl-content-and-assets.md](references/intl-content-and-assets.md) | Load when designing message catalogs, key schemas, or localized assets |
| Testing and QA | [references/intl-testing-and-qa.md](references/intl-testing-and-qa.md) | Load for pseudolocalization, lint rules, and visual regression gates |

## Workflow

Bind run-scoped state paths once before Step 1 and reuse `I18N_RUN_ID` across all steps:

```zsh
I18N_RUN_ID="${I18N_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
I18N_RUN_DIR="${I18N_RUN_DIR:-.agents/state/i18n/$I18N_RUN_ID}"
mkdir -p "$I18N_RUN_DIR"
```

### Step 1. Stack and inventory reconnaissance

Detect existing i18n tooling and catalogs before adding dependencies:

```zsh
head -n 60 package.json pyproject.toml composer.json Gemfile go.mod 2>/dev/null
grep -rIl --exclude-dir={node_modules,.git,dist,build,vendor} -E 'i18next|react-intl|vue-i18n|next-intl|formatjs|gettext|babel|lingui|MessageFormat' . | head -n 30
find . -path ./node_modules -prune -o \( -name '*.po' -o -name '*.xliff' -o -name '*.arb' -o -name '*.ftl' -o -name 'messages*.json' -o -name 'locales' -o -name 'i18n' \) -print 2>/dev/null | head -n 30
```

Extend detected libraries instead of adding competing stacks. Write `detected_libraries`, `catalog_paths`, `in_scope_languages`, `in_scope_domains`, and `mode` to `$I18N_RUN_DIR/scope.json`.

Completion criterion. `$I18N_RUN_DIR/scope.json` exists on disk with `detected_libraries`, `catalog_paths`, `in_scope_languages`, `in_scope_domains`, and `mode`.

### Step 2. Domain audit and severity classification

Load only the reference modules matching `in_scope_domains` from `## Reference quick routing`, then scan for hardcoded locale defects using BSD-compatible probes:

```zsh
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E 'toLocaleDateString\(\)|toLocaleString\(\)|new Date\(.*\)\.getDate\(\)' . | head -n 100
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E '\.toUpperCase\(\)|\.toLowerCase\(\)' . | head -n 100
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E '=== *1|=== *0|count *[<>=]+ *1|\$\{count\}' . | head -n 100
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E 'margin-left|margin-right|padding-left|padding-right|text-align:[[:space:]]*(left|right)|left:|right:' . | head -n 100
grep -rn --exclude-dir={node_modules,.git,dist,build,vendor} -E '\.sort\(\)|ORDER BY' . | head -n 100
```

Classify findings as `Critical` (data corruption such as UTC wall-clock drift, `parseFloat` on localized numbers, or mid-grapheme slicing), `High` (broken grammar, `count === 1`, code-unit sorting, server-TZ dates), `Medium` (physical CSS, stitched sentences, fixed date formats), or `Low` (missing `lang` attributes or pseudolocale CI). Write `file.ext:line`, severity, rule ID, and remediation to `$I18N_RUN_DIR/audit-report.md`. Halt here in Audit mode.

Completion criterion. `$I18N_RUN_DIR/audit-report.md` exists on disk with `file.ext:line` citations and severity classifications; in Audit mode `git diff --name-only` reports zero modified repository files.

### Step 3. Ordered implementation (`Implementation` mode only)

Apply changes strictly in sequence across scoped domains:

1. Locale negotiation, storage, and boundary resolution.
2. Catalog layout, key naming, and named interpolation parameters.
3. String extraction replacing hardcoded UI copy.
4. Explicit-locale date, time zone, currency, and unit formatters.
5. ICU plural and gender messages using CLDR categories.
6. CSS logical properties (`margin-inline-start`, `padding-inline-end`) and root `dir` attributes.
7. Locale-aware `Intl.Collator` sorting and `Intl.Segmenter` grapheme operations.
8. Pseudolocale test fixtures and CI lint checks.

Completion criterion. Scoped defects in `$I18N_RUN_DIR/audit-report.md` are remediated in order and documented in `$I18N_RUN_DIR/implementation-log.md`.

### Step 4. Verification (`Implementation` mode only)

Resolve project build and test commands from lockfiles (`pnpm-lock.yaml`, `yarn.lock`, `bun.lock`, `bun.lockb`, `package-lock.json`, `poetry.lock`, `uv.lock`, `Pipfile.lock`, `composer.lock`), save them to `$I18N_RUN_DIR/verification-commands.txt`, execute them, and record raw output in `$I18N_RUN_DIR/verification.txt`. Confirm audited views render all in-scope locales without default-key fallbacks, zero un-scoped `toLocaleDateString()` or `count === 1` checks remain in scoped paths, and pseudolocale checks pass without overflow.

Completion criterion. Resolved build and test commands exit with status `0` and `$I18N_RUN_DIR/verification.txt` records passing output with zero unresolved scoped findings.

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| I18N-1 | Duplicate stack | Installs a second i18n library without auditing dependencies | Creates colliding catalogs and runtime bloat | Audit dependencies in Step 1 and extend existing libraries |
| I18N-2 | Hardcoded plural | Uses `count === 1 ? 'item' : 'items'` conditionals | Breaks languages with zero, few, or many CLDR categories | Use ICU `plural` messages with CLDR categories |
| I18N-3 | Naive number parse | Parses localized currency or decimals with `parseFloat` | Misreads `1.234,56` as `1.234` in comma-decimal locales | Use locale-aware parsers or store canonical numeric values |
| I18N-4 | Unspecified locale | Calls formatters without passing an explicit resolved locale | Inherits server OS locale unpredictably in production | Pass explicit resolved BCP 47 locale and IANA time zone |
| I18N-5 | Floating instant | Stores local wall-clock appointments as raw UTC instants | Shifts scheduled wall-clock times across DST rule changes | Store UTC instants with separate IANA time zone identifiers |
| I18N-6 | Physical CSS directions | Uses `margin-left`, `padding-right`, or `text-align: left` | Fails to mirror layouts in RTL languages | Use logical CSS (`margin-inline-start`, `padding-inline-end`, `start`) |
| I18N-7 | Code-unit sort | Calls bare `.sort()` on user-facing strings | Orders accented and non-ASCII strings by UTF-16 code units | Sort with `Intl.Collator(locale).compare` |
| I18N-8 | Sentence stitching | Concatenates translated fragments via `+` or template strings | Breaks grammatical word order across languages | Author full sentence templates with named placeholders |
| I18N-9 | Grapheme slicing | Truncates Unicode text via `.substring()` or `.slice()` | Splits surrogate pairs, ZWJ emoji, and Indic clusters | Segment text with `Intl.Segmenter` at grapheme granularity |

## Boundary isolation

Confine edits strictly to user-facing copy, translation catalogs, formatting helpers, and layout styles. Never translate or alter database column names, internal event payloads, API route paths, config keys, CLI flags, or test assertion primitives.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Scope and stack | `$I18N_RUN_DIR/scope.json` recorded existing tooling; zero duplicate libraries added |
| String extraction | User-facing copy loaded from catalogs with named placeholders and zero stitching |
| Formatting and plurals | Formatters pass explicit BCP 47 locale and IANA TZ; plurals use ICU CLDR syntax |
| Layout and Unicode | CSS logical properties, `dir`/`lang` attributes, `Intl.Collator`, and `Intl.Segmenter` enforced |
| Expansion and QA | Pseudolocale tests verify zero truncated containers and zero unextracted strings |
| Verification exit | Build and test suite exit `0` with raw output saved to `$I18N_RUN_DIR/verification.txt` |
