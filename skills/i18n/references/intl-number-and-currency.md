# Numbers, currency, units, and measurement

Locale number separators, digit shaping, strict parsing, money precision, rounding reconciliation, compact notation, and unit formatting.

## 1. Canonical storage, formatting, and parsing

| Domain | Canonical choice | Boundary rule |
| --- | --- | --- |
| Money arithmetic | Integer minor units (`BIGINT`) or exact `Decimal`/`BigDecimal` constructed from **strings** | Never store money in `float`/`double`/`REAL` (`0.1 + 0.2`, `toFixed()`, `Decimal(0.1)` artifacts); handle `MGA`/`MRU` base-5 minor units explicitly |
| Parsing user input | `babel.numbers.parse_decimal`, PHP `NumberFormatter::parseCurrency`, Java `ParsePosition`, .NET `decimal.Parse` | Never use `parseFloat`/`Number` on locale text; JS needs `formatToParts` digit/separator normalization + `/^[+-]?\d*\.?\d+$/` check |
| Currency precision | Read print digits from CLDR/ICU (`resolvedOptions().maximumFractionDigits`) | ISO minor units diverge (`IQD` ISO 3 vs CLDR 0; `HUF` ISO 2 vs CLDR 0; `JPY`/`IDR`/`VND` 0; `KWD`/`BHD` 3; `CLF`/`UYW` 4) |
| Currency symbol display | Use `currencyDisplay: "code"` (`CAD 1,234.50`) in ledgers/multi-currency UI | At least 12 currencies use `$`; `"narrowSymbol"` collapses `CA$` and `$`; `"name"` outputs CLDR plural words |
| Percentages & units | `style: "percent"` multiplies by `100` (`0.45 -> 45%`); `style: "unit", unit: "percent"` does not | `style: "unit"` accepts 45 CLDR units (`permille` throws); use `unitDisplay: "long"` in prose (pluralized in `pl`/`ru`) |

## 2. Separators, digit shapes, rounding, and pitfalls

| Locale / feature | Canonical behavior | Common trap to avoid |
| --- | --- | --- |
| Separators & grouping | `fr-FR` groups with `U+202F`, `sv-SE`/`ru-RU` with `U+00A0`, `ar-EG` with `٬`/`٫`; `en-IN` uses `[3, 2]` (`1,23,45,678.9`); `pl`/`es`/`it` suppress grouping < 5 digits (`minimumGroupingDigits: 2`) | Replacing ASCII spaces or splitting on `,`/`.` drops `U+202F`; Java `DecimalFormat` lacks 3+2 Indian grouping (unlike `.NET`/ICU) |
| Digit shapes | `ar-EG`/`ar-SA` resolve `arab`; `ar-AE`/`ar-MA`/`ur-PK` resolve `latn`; `fa-IR`/`ur-IN` resolve `arabext` | Never branch on `"ar"` prefix; query `resolvedOptions().numberingSystem` or set explicitly |
| Accounting & negatives | `currencySign: "accounting"` parenthesizes in `en-US`/`nl-NL`, uses `-` in `de-DE`/`it-IT` | Never inspect `(` to check negativity; validate finiteness before formatting (`$NaN`) |
| Rounding mode drift | JS `Intl` and PG/MySQL/SQLite `ROUND` default to `halfExpand` (away from zero); Java/PHP/Python/Go/.NET default to `halfEven` | Pin `roundingMode` / `RoundingMode` / `Decimal.quantize` identically across backend ledger and client; SQLite `DECIMAL(10,2)` does not enforce scale on insert |
| Cash rounding | `CHF`/`CAD` (nearest `0.05`), `DKK` (`0.50`), `HUF` (`5`) | Keep cash (`roundingIncrement: 5` with `minFrac === maxFrac`, no significant digits) separate from card/ledger amounts |
| Compact notation | `de` stays un-abbreviated < 1M; `ja`/`zh` step at `10^4`; `hi`/`en-IN` switch to lakh (`10^5`) and crore (`10^7`) | Never hardcode English `K`/`M`/`B` suffixes or combine `notation: "compact"` with `roundingIncrement` |

## 3. Multi-runtime reference examples

```js
// Inspect runtime CLDR fraction digits and numbering system without hardcoding
const jpyDigits = new Intl.NumberFormat("en", { style: "currency", currency: "JPY" })
  .resolvedOptions().maximumFractionDigits; // 0
const egDigits = new Intl.NumberFormat("ar-EG").resolvedOptions().numberingSystem; // "arab"

// Cash rounding requires fixed equal min/max fraction digits (cannot combine with compact/significantDigits)
const cashChf = new Intl.NumberFormat("de-CH", {
  style: "currency", currency: "CHF", minimumFractionDigits: 2, maximumFractionDigits: 2, roundingIncrement: 5,
}).format(1.23); // "CHF 1.25"
```

```python
from decimal import Decimal, ROUND_HALF_UP
from babel.numbers import parse_decimal, format_currency

amt = parse_decimal("1.234,56", locale="de_DE", strict=True)  # Decimal('1234.56')
arabic = parse_decimal("١٬٢٣٤٫٥٦", locale="ar_EG", numbering_system="default")
rounded = Decimal("2.675").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)  # Decimal('2.68')
formatted = format_currency(Decimal("1234.5"), "KWD", locale="en_US")  # 'KWD1,234.500'
```

See also [intl-pluralization.md](intl-pluralization.md) for long unit/currency-name plurals and [intl-testing-and-qa.md](intl-testing-and-qa.md) for currency matrix testing.
