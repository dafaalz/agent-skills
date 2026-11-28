# Language tags, locales, and language negotiation

BCP 47 tag parsing, canonicalization, RFC 4647 negotiation, CLDR fallback chains, pseudo-locale guards, persistence precedence, and RTL script detection.

## 1. Canonical model and BCP 47 structure

RFC 5646 order is fixed (`language[-script][-region][-variant][-extension][-privateuse]`) and inferred by subtag length (`en-Latn-US` != `en-US-Latn`).

| Concept | Role | Example | Boundary rule |
| --- | --- | --- | --- |
| Language | Selects message catalog | `en`, `zh`, `pt` | Insufficient for formatting or multi-script rendering |
| Script | Selects writing system | `zh-Hans`, `zh-Hant`, `sr-Cyrl`, `sr-Latn` | Never drop; `zh` maximizes to `zh-Hans-CN` and `sr-ME` to `sr-Latn-ME` |
| Region | Drives currency, dates, week start | `US`, `GB`, `IN`, `419`, `001` | `en-GB` renders `USD` as `US$1,234.50` and `05/03/2024` vs US `3/5/24` |
| Locale | Full formatting and catalog tuple | `en-US-u-ca-gregory-nu-latn` | Persist explicit canonical tag; convert POSIX `_` at trust edges |
| Market | Commercial jurisdiction | Storefront country group | Never store a market where a BCP 47 locale tag is expected |

### Multi-runtime parsing and canonicalization quirks

| Runtime API | Underscore (`en_US`) | Deprecated (`iw`, `no`, `id`, `sh`) | Registry check |
| --- | --- | --- | --- |
| JS `Intl.getCanonicalLocales` | Throws `RangeError` | Resolves `iw -> he`, etc. | Structural grammar only |
| JS `Intl.Locale` | Throws `RangeError` | Exposes `.maximize()`/`.minimize()` | Extensions emitted in canonical key order |
| Python `babel.Locale.parse` | Converts `_` via `sep='-'` | Maps `likely_subtags` (`resolve_likely_subtags=True`) | Raises `UnknownLocaleError` when disabled |
| PHP `Locale::canonicalize` | Accepts `_` | **Keeps** `iw`, `sh`, `no`, `id` unmapped | Normalize deprecated aliases at boundary |
| Java `Locale.forLanguageTag` | Returns `"und"` silently | Remaps `iw -> he` | Use `Locale.Builder` to reject malformed tags |
| Go `language.Parse` | Accepts `_` -> `en-US` | Remaps `iw -> he` | Use `Parse` (not `Make`) at untrusted boundaries |

## 2. Negotiation, fallbacks, and pitfalls

| Trap | Why it fails | Concrete mitigation |
| --- | --- | --- |
| Bare `q=0` treated as last choice | RFC 9110 defines `q=0` as **not acceptable**; at most 3 decimal digits (`q=0.333`) | Drop `q === 0` before sorting descending; default missing `q` to `1` |
| RFC 4647 Lookup (`Locale::lookup`) | Lookup truncates **the range**, so `en` returns `""` or `null` against `en-US` | Expand ranges into prefix chains or use Basic Filtering with an explicit miss default |
| Hand-rolled subtag truncation | CLDR parents are non-prefix (`en-GB -> en-001 -> en`, `es-AR -> es-419 -> es`, `zh-Hant -> und`) | Query library/CLDR parent tables (`parent_exceptions`) |
| Accepting pseudo-locales or specials | `en-XA`, `ar-XB`, `qps-*`, `und`, `mul`, `zxx` pass structure validation | Reject `XA`/`XB` regions, `qps` language, and special scope codes before storage |
| Default `localeMatcher: "best fit"` | Engine-defined heuristics diverge across browsers/runtimes | Pass `localeMatcher: "lookup"` where reproducibility is required |
| Dropping provenance or region on persist | Overwriting explicit UI choice with `Accept-Language` or Geo-IP breaks user intent | Rank Explicit picker > Stored preference > `Accept-Language` > Geo-IP; store `ui_language`, `formatting_locale`, `locale_source` |
| Missing `Vary: Accept-Language` | Shared caches serve visitor 1's language to visitor 2 | Send `Vary: Accept-Language` and include cookie/geo factors in cache keys |
| Inferring RTL from bare language code | Multi-script tags flip direction (`az`, `pa`, `ku`, `ha`, `ms`, `ur`, `sd`); `mn-Mong` is `ltr` | Resolve direction from maximized script via `getTextInfo().direction` or CLDR `RTL=YES` |

## 3. Verification examples

```js
// Reject pseudo-locales and special non-language codes before saving or matching
const PSEUDO_REGIONS = new Set(["XA", "XB"]);
const SPECIAL_CODES = new Set(["und", "mul", "zxx"]);

function isServableLocale(tag) {
  const { language, region } = new Intl.Locale(tag);
  return !PSEUDO_REGIONS.has(region) && !SPECIAL_CODES.has(language) && !/^qps$/i.test(language);
}

// Parse Accept-Language dropping q=0 entries
function parseAcceptLanguage(header) {
  return header
    .split(",")
    .map((entry) => {
      const [range, ...params] = entry.trim().split(";");
      const qp = params.find((p) => p.trim().startsWith("q="));
      return { range: range.toLowerCase(), q: qp ? Number.parseFloat(qp.split("=")[1]) : 1 };
    })
    .filter((item) => item.q > 0 && Number.isFinite(item.q))
    .sort((a, b) => b.q - a.q);
}
```

```python
from babel import Locale
from babel.core import negotiate_locale

Locale.parse("ar-SA", sep="-").text_direction   # 'rtl'
Locale.parse("az-Arab", sep="-").text_direction # 'rtl' (vs 'ltr' for 'az')
negotiate_locale(["de_DE", "en_US"], ["de_DE", "de_AT"])  # 'de_DE'
```
