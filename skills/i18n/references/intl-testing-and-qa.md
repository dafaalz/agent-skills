# Localization testing and QA

Pseudolocalization gates, static key/ICU linters, minimal locale test matrix, clock/timezone freezing, visual overflow checks, and font coverage verification.

## 1. Pseudolocalization and static QA gates

| Ecosystem / tool | Configuration or command | Verification invariant |
| --- | --- | --- |
| ICU / Android (`en-XA`, `ar-XB`) | `debug { pseudoLocalesEnabled true }` (guard `resourceConfigurations`) | Expands >= 50% with brackets (`[Ñöṽéɱƀéŕ ...]`); plain ASCII reveals unextracted strings, split brackets expose concatenation |
| Xcode / macOS | Double-Length / RTL Pseudolanguage (`-NSDoubleLocalizedStrings YES`) | Keep out of release builds; verify RTL layout without reading Arabic |
| FormatJS CLI / ESLint | `formatjs compile --ast --pseudo-locale en-XA`; `formatjs/no-invalid-icu`, `no-literal-string-in-jsx`, `enforce-plural-rules`, `enforce-description` | FormatJS uses `en-XB` for bidi; lint catches JSX attributes (`aria-label`, `title`, `alt`, `placeholder`) only when configured |
| Key completeness | `npx i18n-unused display-missed --fail-on-missed`; `lingui compile --strict`; `flutter gen-l10n --untranslated-messages-file` | Gate source-side missing/unused keys at `0`; gate target translation coverage as a **delta** against base branch |
| Font glyph coverage | `fontkit` (`!font.hasGlyphForCodePoint(cp)`) across sample matrix strings | Catch `□□□` tofu at build time (`document.fonts.check()` only verifies face load, not per-glyph coverage) |

## 2. Minimal locale test matrix and clock/TZ fidelity

| Matrix slot | Recommended locales | What it catches |
| --- | --- | --- |
| Base / long-word LTR | `en-US`, `de-DE`, `fi`, `hu`, `tr-TR` | Fixed-width overflow, compound nouns, Turkish `I`/`ı` casing |
| RTL & BiDi | `ar-EG`, `he-IL`, `fa-IR`, `ur` | Physical CSS leaks, unmirrored directional icons, mixed LTR tokens |
| CJK wrapping & fonts | `ja-JP`, `zh-Hans`, `ko-KR` | `line-break` kinsoku, missing glyphs, line-height clipping |
| Plurals & non-Latin digits | `ru-RU` (`4` plurals), `ar-EG` (`6` plurals, `arab`), `fa-IR` (`arabext`), `bn-BD`, `mr-IN`, `my-MM` | Missing `few`/`many` branches (`ru`/`cs` now 4-form in CLDR); **`hi`/`th`/`ta`/`ur-PK` default to `latn` digits** |
| Non-Gregorian & TZ offsets | `th-TH` (`buddhist`), `ar-SA`, `Asia/Kathmandu` (`+05:45`), `Australia/Lord_Howe` (`+10:30`) | Hardcoded `offset * 60` math, Gregorian year assumptions |

Key invariants:
- Never mock `Intl`; assert `Intl.NumberFormat.supportedLocalesOf(locales)` matches expected tags and log `process.versions.icu` to detect `small-icu`.
- Freeze both the UTC instant **and** timezone (`Playwright` `context` `locale` + `timezoneId`, `page.clock`, runner `TZ=UTC`, Python `freezegun`). Test real DST gap/overlap boundaries (`2026-03-08T07:30:00Z` / `2026-11-01T06:30:00Z` in `America/New_York`).
- Verify `<html lang="..." dir="...">`, WCAG 3.1.2 inline `<span lang="...">`, 200% zoom, and DOM `scrollWidth <= clientWidth + 1` assertions per matrix locale with CI `fail-fast: false`.

## 3. Verification snippets (Playwright, Python, CI)

```ts
import { test, expect } from "@playwright/test";

test.use({ locale: process.env.LOCALE ?? "en-US", timezoneId: process.env.TZ_ID ?? "UTC" });

test("renders localized state without overflow", async ({ page }) => {
  await page.clock.install({ time: new Date("2026-03-08T07:30:00Z") });
  await page.goto("/");
  await expect(page).toHaveScreenshot(`${process.env.LOCALE ?? "en-US"}-home.png`);
  const clipped = await page.locator("[data-overflow-check]")
    .evaluateAll((els) => els.filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent));
  expect(clipped).toEqual([]);
});
```

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from freezegun import freeze_time

@freeze_time("2026-11-01 06:30:00", tz_offset=0)
def test_ambiguous_hour():
    ny = datetime(2026, 11, 1, 6, 30, tzinfo=ZoneInfo("America/New_York"))
    assert ny.hour == 1 and ny.fold == 1
```
