# Unicode text processing and segmentation

Normalization forms, UAX #29 grapheme segmentation, CJK line breaking, Unicode case folding, character encodings, and UTS #39 confusables.

## 1. Normalization, segmentation, and multi-runtime APIs

| Operation | Canonical tool across runtimes | Key invariant |
| --- | --- | --- |
| Identity storage | `NFC` before storing, hashing, or indexing (`s.normalize("NFC")`, Python `unicodedata`, PG `normalize(..., NFC)`) | NFC/NFD spellings of `é` (`U+00E9` vs `e + U+0301`) differ bytewise; hash passwords as NFC, never lossy `NFKC` |
| Identifier lookup | Derived `NFKC` + full casefold copy (`unicodedata.normalize("NFKC", s).casefold()`, PHP `Normalizer::NFKC_CF`) | Never overwrite canonical display data with `NFKC` (folds ligatures, superscripts, `µ`, fullwidth letters) |
| Grapheme length/slice | JS `Intl.Segmenter(locale, { granularity: "grapheme" })`, Python `regex` `\X`, PHP `grapheme_strlen`, Java `BreakIterator.getCharacterInstance()`, Go `rivo/uniseg`, Rust `unicode-segmentation` | `"👨‍👩‍👧"` is 8 UTF-16 units, 5 code points, **1 grapheme cluster**; never slice/reverse via `.length`, `.slice()`, `[...s]`, or `split("")` |
| Word/sentence breaks | `Intl.Segmenter("ja", { granularity: "word" })` (filter `s.isWordLike`) | CJK, Thai, Lao, Khmer, and Myanmar do not delimit words with spaces; Indic virama conjuncts follow UAX #29 GB9c |
| Regex emoji & escapes | JS `/\p{RGI_Emoji}/v` | `\p{Emoji}` matches digits `0-9`, `#`, `*`, and fragments; JS/Python `re`/Go/Rust `regex` lack `\X` |

## 2. Wrapping, casing, encodings, and security pitfalls

| Trap | Why it fails | Concrete fix |
| --- | --- | --- |
| `word-break: break-all` on CJK | CSS spec excludes CJK from `break-all` (no-op); `keep-all` overflows prose | Use `line-break: strict` (or `loose`), `word-break: normal`, `overflow-wrap: break-word` (`anywhere` shrinks `min-content`) |
| `toLowerCase()` for matching | Loses Turkish `I -> ı`, `i -> İ`, German `ß -> SS` (`Straße` != `STRASSE`), Greek final `ς` | Use Unicode case folding (`casefold()`, Go `cases.Fold()`, Java `Locale.ROOT`) or `Intl.Collator` `base`; pass explicit locale for display (`toLocaleLowerCase("tr")`) |
| No-arg `toLocaleLowerCase()` | Inherits unpredictable host/container locale | Pass explicit BCP 47 locale tag |
| Ignoring BOM or WHATWG aliases | `new TextDecoder("utf-8", { ignoreBOM: true })` **keeps** BOM; WHATWG maps `iso-8859-1` to `windows-1252` (`0x80` -> `€`) | Use `fatal: true` on `TextDecoder`, `utf-8-sig` / `errors="strict"` in Python, `mb_detect_encoding(..., true)` in PHP |
| MySQL `utf8` columns | `utf8` aliases 3-byte `utf8mb3`, corrupting emoji and astral Han | Declare `utf8mb4` on every user-text column |
| Mixed-script / homoglyph IDs | Cyrillic `а`/`е`/`о` spoof Latin usernames and slugs | Enforce UTS #39 restriction levels and `confusables.txt` (`SpoofChecker`) on create **and** rename |

## 3. Multi-runtime reference examples

```js
// Grapheme-safe segmentation and strict UTF-8 / BOM / case rules
const seg = new Intl.Segmenter("en", { granularity: "grapheme" });
const clusters = [...seg.segment("👨‍👩‍👧 a")].map((s) => s.segment); // ['👨‍👩‍👧', ' ', 'a']

"I".toLocaleLowerCase("tr"); // "ı" (U+0131)
"é".normalize("NFC") === "e\u0301".normalize("NFC"); // true
new TextDecoder("utf-8", { fatal: true }).decode(bytes);
```

```python
import unicodedata, regex

assert unicodedata.normalize("NFC", "e\u0301") == "é"
assert "STRASSE".casefold() == "straße".casefold()
clusters = regex.findall(r"\X", "👨‍👩‍👧 a")  # ['👨‍👩‍👧', ' ', 'a']
```

See also [intl-collation-and-sorting.md](intl-collation-and-sorting.md) for cross-locale sorting and [intl-bidi.md](intl-bidi.md) for bidirectional text isolation.
