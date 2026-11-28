# Dates, times, time zones, and calendars

Separating UTC instants, IANA zones, and date-only calendar values across JavaScript, Python, SQL, PHP, Java, and Go.

## 1. Temporal data model and canonical APIs

| Concept | Role | Canonical storage | Avoid |
| --- | --- | --- | --- |
| Instant | Exact point on UTC timeline | Epoch / PG `timestamptz` / SS `datetimeoffset` + IANA zone ID | PG `timestamp without time zone` or bare fixed offsets (`+05:45`) |
| Time zone | Region DST + offset history | IANA `Area/Location` (`America/New_York`, `Asia/Kathmandu`) | Abbreviations (`EST` -> `America/Panama`), `Etc/GMT+5` sign inversion |
| Date-only | Birthday, invoice date, holiday | SQL `DATE` / `Temporal.PlainDate`, formatted with `timeZone: "UTC"` | Storing as `00:00:00Z` and rendering locally (west of UTC loses 1 day) |
| Interchange vs UI | Machine wire vs human display | ISO 8601 (`toISOString()`, RFC 3339) for APIs/logs; `Intl` / ICU for UI | ISO dates in UI (`2026-03-29`) or localized strings in API payloads |
| Durations & intervals | Elapsed or relative spans | `Intl.DurationFormat` (feature-detected), `Intl.RelativeTimeFormat`, `formatRange()` | Concatenating `"1 hr 30 min"` or using `formatRange(b, a)` without sorting inputs |

## 2. Locale, calendar, DST, and runtime pitfalls

| Trap | Why it fails | Concrete fix |
| --- | --- | --- |
| Passing `skeleton` or `week` to `Intl.DateTimeFormat` | JS `Intl` ignores unknown keys silently (`dateStyle` + component throws `TypeError`) | Request fields directly (`year`, `month`, `day`); resolve CLDR skeletons via ICU `DateTimePatternGenerator` / PHP `IntlDatePatternGenerator` |
| Validating zones with `supportedValuesOf('timeZone')` | List omits `'UTC'` and legacy aliases (`Asia/Calcutta` vs `Asia/Kolkata`) | Normalize alias pairs; never assume zone list equality for validation |
| Letting calendar default from language | `th-TH` defaults to `buddhist`, `fa-IR` to `persian`, `islamic` vs `islamic-tbla` differ by a day | Set calendar explicitly (`-u-ca-islamic-umalqura` or `calendar` option) and always emit `era` with `year` for `japanese` |
| Mixing ISO week number with calendar year | `2027-01-01` belongs to `2026-W53-5`; `minimalDays` was removed from `getWeekInfo()` (Chrome 136+, absent in Firefox) | Emit `yearOfWeek` alongside `weekOfYear`; feature-detect `getWeekInfo()` / fallback to `weekInfo` (`Java WeekFields` for `minimalDays`) |
| Hardcoding 60-min DST shifts or ignoring gaps | `Australia/Lord_Howe` shifts 30m; nonexistent local hours diverge across Go (`01:30`), JS/Java (`03:30`), Python (`fold=0/1` `==` `True`) | Resolve DST gaps/overlaps explicitly via `Temporal.ZonedDateTime` (`disambiguation`, `offset`), Python `fold`, or Java `ZonedDateTime.ofStrict`; add `{ days: 1 }` not `{ hours: 24 }` for wall-clock days |
| Calling `new Date("2026-03-29").getDate()` | Date-only strings parse as UTC midnight while `getDate()` reads host zone (`28` west of UTC) | Keep date-only values in `PlainDate` or format explicitly with `timeZone: "UTC"` |
| SQLite / MySQL column confusion | MySQL `DATETIME` ignores session zone; SQLite has no enforcement | Use PG `timestamptz` / MySQL `TIMESTAMP` + explicit app zone conversion |

## 3. Multi-runtime reference examples

```js
// Feature-detect Temporal (ES2026; load @js-temporal/polyfill if missing)
const meeting = Temporal.ZonedDateTime.from("2026-03-08T02:30[America/New_York]", {
  disambiguation: "earlier",
});

// CLDR fields (no skeleton option in JS Intl) and Japanese era extraction
const eraParts = new Intl.DateTimeFormat("en-US", {
  calendar: "japanese", year: "numeric", era: "long", timeZone: "UTC",
}).formatToParts(new Date("2019-05-01T12:00:00Z"));
```

```php
$pattern = (new IntlDatePatternGenerator('de_DE'))->getBestPattern('yMMMd');
echo (new IntlDateFormatter('de_DE', IntlDateFormatter::NONE, IntlDateFormatter::NONE,
    'Europe/Berlin', IntlDateFormatter::GREGORIAN, $pattern
))->format(new DateTimeImmutable('2026-03-29T12:00:00Z')); // '29. März 2026'
```

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ny = ZoneInfo("America/New_York")
a = datetime(2026, 11, 1, 1, 30, tzinfo=ny, fold=0)  # -04:00 (UTC 05:30)
b = datetime(2026, 11, 1, 1, 30, tzinfo=ny, fold=1)  # -05:00 (UTC 06:30); note a == b is True
instant_a = a.astimezone(timezone.utc)
```

See also [intl-pluralization.md](intl-pluralization.md) for pluralized duration/relative units and [intl-testing-and-qa.md](intl-testing-and-qa.md) for DST transition test vectors.
