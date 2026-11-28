# Pluralization, gender, and ICU MessageFormat

CLDR plural categories, operands, ICU MessageFormat 1.0/2.0, Project Fluent, grammatical gender/case agreement, and AST-safe extraction.

## 1. CLDR plural model and runtime matrix

Plural selection belongs to the **language**, never English `count === 1`. French maps `0` and `1.5` to `one`; `ru`/`cs` require 4 cardinal categories (`one`, `few`, `many`, `other` including decimal `many`); `ar`/`cy` use all 6 (`zero`, `one`, `two`, `few`, `many`, `other`); `ja`/`zh`/`ko`/`th`/`vi`/`id` use `other` only. CLDR operands (`n`, `i`, `v`, `w`, `f`, `t`, `c`/`e`) differentiate `1` (`v=0 -> one`) from `1.0` (`v=1 -> other`).

| Construct / runtime | Behavior and canonical syntax | Boundary rule / limitation |
| --- | --- | --- |
| `Intl.PluralRules` | `{ type: "cardinal" \| "ordinal" }`, `.selectRange(start, end)` | Ordinals (`2 -> "two"`) differ from cardinals; hoist per locale |
| ICU MF1 `plural` / `selectordinal` | `{n, plural, offset:1 =0 {None} one {# item} other {# items}}` | `other` is mandatory; `=0`/`=1` match **before** `offset`, `#` renders `n - offset` |
| ICU MF1 `select` & quoting | `{g, select, female{…} other{…}}`; quote `'{'`, `''`, `'#'` | Use `select` on noun gender/case attributes carried in data; never omit `other` |
| ICU MF2 (TR35 Part 9) | `.input {$count :number}` `.match $count` `one {{…}}` `* {{…}}` | Explicit catch-all `*`; removes apostrophe quoting hazards (`com.ibm.icu.message2`) |
| `intl-messageformat` / PHP `MessageFormatter` | Full MF1 + FormatJS `formatToParts` + `onError` hook | Pass raw numbers (`{count, number}`), never pre-formatted locale strings |
| JDK `java.text.MessageFormat` | `{0, choice, ...}` interval format only | Not ICU; lacks CLDR `plural`/`selectordinal` (use `com.ibm.icu.text.MessageFormat`) |
| Project Fluent | Variant lists + terms for gender/case (`NUMBER($count)`) | Best fit when noun declension/case varies (`@fluent/bundle`, `fluent-bundle`) |
| `gettext` / `ngettext` | Header `Plural-Forms: nplurals=N; plural=...` | Verify `nplurals` matches CLDR (`6` `ar`, `4` `ru`); lacks nesting, `select`, and ordinals |

## 2. Grammar, extraction, and common pitfalls

| Trap | Why it fails | Concrete fix |
| --- | --- | --- |
| Ternary `count === 1 ? s : p` | Wrong for French `0`/`1.5`, English `1.0`, Slavic `few`/`many`, and Arabic `6` forms | Replace with ICU `plural`, `Intl.PluralRules`, or `ngettext` in catalog |
| String concatenation or `sprintf` | Verb-final (`ja`/`ko`/`tr`) and VSO (`cy`/`ga`) languages reorder clauses; Slavic adjectives/verbs decline with nouns | Keep full sentence inside one catalog entry with named arguments (`{count}`, `{author}`) |
| Positional indexes `{0}`, `{1}` | Translators cannot track arguments and inserting `{0}` shifts every index | Use named placeholders `{name}` wherever runtime supports them |
| Same catalog entry for different cases | Russian nominative (`файл`) differs from prepositional (`файле`) | Keep distinct IDs / `msgctxt` per syntactic role or avoid bare noun substitution |
| English `en-XA` masking plural bugs | English-derived pseudo-locales expose only `one`/`other` | Parse ICU AST (`formatjs` `TYPE.literal`) so braces survive, and test `ru`/`ar` stress branches (`=0`, `two`, `few`, `many`) |

## 3. Multi-runtime reference examples

```js
import IntlMessageFormat from "intl-messageformat";

const pattern = `{count, plural, offset:1
  =0 {No one replied to {subject}}
  =1 {{author} replied to {subject}}
  one {{author} and one other replied to {subject}}
  other {{author} and # others replied to {subject}}}`;

new IntlMessageFormat(pattern, "ru").format({ count: 5, author: "Ana", subject: "v2" });
new Intl.PluralRules("en", { type: "ordinal" }).select(2); // "two" -> "2nd"
```

```php
\MessageFormatter::formatMessage('ru', $pattern, ['count' => 5, 'author' => 'Ana', 'subject' => 'v2']);
```

```bash
formatjs extract 'src/**/*.{ts,tsx}' --out-file lang/en.json
formatjs compile lang/ru.json --ast --out-file compiled-lang/ru.json
pybabel extract -F babel.cfg -o messages.pot . && pybabel compile -d locale
```

See also [intl-content-and-assets.md](intl-content-and-assets.md) for rich-text tag placeholders and [intl-testing-and-qa.md](intl-testing-and-qa.md) for AST-safe pseudolocalization.
