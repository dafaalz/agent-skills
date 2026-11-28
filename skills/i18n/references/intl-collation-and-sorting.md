# Collation, sorting, and string comparison

Locale-aware collation, search matching, case-folded identity keys, database/app alignment, tie-breaking, and deduplication.

## 1. Canonical collation model and database alignment

Default `.sort()`, `<`, and `===` compare UTF-16 code units (`"Z" < "a" < "é" < "Å"`), not human alphabetical order. Route display sorting and matching through UCA/CLDR collators (`sensitivity` selects primary base letter, secondary accent, or tertiary case).

| Aspect | Runtime / system | Behavior and canonical option |
| --- | --- | --- |
| Display sort | JS `Intl.Collator(locale, { sensitivity })` | Hoist instance outside comparators; verify tailoring with `resolvedOptions()` |
| Variant tailoring | `-u-co-*` or `collation` option | `de-u-co-phonebk` folds `ä -> ae`; `sv` places `å, ö` after `z` (unlike `de` or DUCET) |
| Numeric strings | `numeric: true` / PHP `NUMERIC_COLLATION` | Compares embedded digit runs numerically (`"file2" < "file10"`); requires `ignorePunctuation` for separators |
| Python | `icu.Collator` (PyICU) | Prefer over `locale.strxfrm`, which silently falls back to `C` collation if OS locales are missing |
| PostgreSQL | `provider = icu` (`CREATE COLLATION ...`) | Stable across OS upgrades (unlike `libc` glibc upgrades) |
| MySQL 8.0 | `utf8mb4_0900_ai_ci` vs `_as_cs` | Use `_as_cs` for unique identifier keys so `'Jose'` and `'José'` do not collide |
| SQL Server / Mongo | `COLLATE ..._CI_AS` / `{ collation: { strength } }` | SQL Server collation also governs `=` and unique indexes |

## 2. Locale sorting and comparison pitfalls

| Trap | Why it fails | Concrete fix |
| --- | --- | --- |
| Missing locale/options in `localeCompare` | Uses unpredictable server/CI runtime default locale | Use hoisted `new Intl.Collator(locale, { sensitivity, numeric })` |
| Mixing `usage: "search"` for ID equality | `"search"` merges accents (`Straße` == `strasse` in `de`) | Keep `usage: "sort"` for identity/ordering; reserve `"search"` for substring matching |
| `caseFirst: "upper"` with `"base"`/`"accent"` | `caseFirst` acts at tertiary level and is ignored | Pair `caseFirst` with `sensitivity: "case"` or `"variant"` |
| Sorting paginated DB rows twice | `ORDER BY LIMIT/OFFSET` + in-app `.sort()` drops/repeats rows across pages | Pick one layer (DB or app) to own sort; always add a unique tiebreaker (`ORDER BY name COLLATE ..., id`) |
| Treating `.compare` as a sort key | Comparator runs `O(n log n)` calls and cannot be DB-indexed | Store a canonical DB collation column or a folded sort key (`NFKD` + casefold minus combining marks) |
| `toLowerCase()` or raw `Set`/`Map` for keys | Not inverse-safe (`ß -> SS`, `İ -> i\u0307`) and misses NFC/NFD (`é` vs `e\u0301`) | Normalize (`NFKC`/`NFC`) + casefold for tokens; `tr`/`az` need `toLocaleLowerCase("tr")` for display |
| Using code units `s[i]` in search | Splits UTF-16 surrogate pairs | Iterate code points (`Array.from`) or precompute folded search keys |

## 3. Multi-runtime reference examples

```javascript
// Display sort with numeric awareness and deterministic tiebreaker
const svSort = new Intl.Collator("sv", { sensitivity: "variant", numeric: true });
rows.sort((a, b) => svSort.compare(a.name, b.name) || a.id - b.id);

// Verify requested tailoring was not silently dropped
const phonebk = new Intl.Collator("de-u-co-phonebk");
const appliedCollation = phonebk.resolvedOptions().collation;
```

```sql
-- PostgreSQL ICU collation with stable unique tiebreaker
SELECT id, name FROM users ORDER BY name COLLATE "de-DE-x-icu", id;
```

```python
import unicodedata

# Derived accent/case-folded search key (keep canonical NFC/NFKC column separate)
def search_key(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))
```

See also [intl-text-processing.md](intl-text-processing.md) for Unicode normalization and case folding mechanics, and [intl-testing-and-qa.md](intl-testing-and-qa.md) for testing locale-specific fixtures (`å/ä/ö`, `æ/ø`, `ß`, `I/ı/İ`).
