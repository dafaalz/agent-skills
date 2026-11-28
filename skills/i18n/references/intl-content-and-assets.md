# Content, catalogs, assets, and cultural adaptation

Message catalog keying, serialization hygiene, placeholder safety, expansion resilience, regional forms, script fonts, and regulated copy.

## 1. Catalog formats, composition, and asset contracts

| Approach / format | Canonical behavior | Avoid |
| --- | --- | --- |
| Catalog keying | Use symbolic ID + source value (`Fluent`, `ARB`, Apple `.xcstrings`) or inline `defaultMessage` (`FormatJS`) | Source-string keys (`msgid "Sign in"`), where minor edits orphan all translations |
| Version control | Commit canonical source catalog, glossary, and TMS config (`crowdin.yml`, `phrase.yml`); mark `linguist-generated=true` | Committing round-trip XLIFF/TMX exports, build artifacts (`.mo`), `#, fuzzy` machine strings, or using `merge=union` |
| XLIFF state & gettext | Verify XLIFF 1.2 `<target state>` vs 2.x `<segment state>`; lint PO via `msgfmt --check --check-format` | Shipping unverified `printf` conversions or assuming XLIFF 1.2 attributes work on 2.x |
| Sentence composition | Keep whole clauses + named placeholders (`{name}`) or explicit positional indexes (`%1$s`, `%1$@`, `%[1]s`) | Stitching `"You have " + n + " items"`, fragmenting links (`t("a") + <a> + t("b")`), `(s)` suffixes, or bare `%s` |
| ICU & framework escaping | Use `''`/`'{'`, `{"..."}` (Fluent), `\@`/`\?` (Android), rich-text components (FormatJS/`vue-i18n`/`data-l10n-name`) | Assigning translated strings to `innerHTML` |
| Language pickers | Display localized language names sorted via `Intl.DisplayNames` + explicit script tags (`zh-Hans`, `zh-Hant`) | Country flag icons (`en` / `es` / `ar` span dozens of states) |

## 2. Cultural adaptation, forms, fonts, and regulated copy

| Domain | Rule and concrete target | Common failure mode |
| --- | --- | --- |
| Layout expansion | German/Finnish grow 30% to 40%; use `min-inline-size`, `min-width: 0` (flex), `minmax(0, 1fr)` (grid), `overflow-wrap: anywhere` | Fixed button/tab widths or `white-space: nowrap` clipping labels; `60ch` Latin width fails on CJK |
| Truncation & wrapping | Truncate on `Intl.Segmenter` grapheme clusters (`granularity: "grapheme"`); set `lang` for `hyphens: auto`; use `word-break: keep-all` for Korean | Never clamp legal/error disclosures; never use `word-break: break-all` on Thai/CJK prose |
| Addresses & phones | Follow CLDR / `libaddressinput` token order; store E.164 + parse region (`libphonenumber`) | Requiring `ZIP` regex (`^\d{5}$`), splitting House Number before Street for `DE`, or `\d{10}` phone checks |
| Personal names & IDs | Label `Given`/`Family` (or optional `Full name`); allow >= 50 chars and mononyms; never `text-transform: capitalize` | Requiring `Last name` blocks Indonesian mononyms; `capitalize`/`uppercase` corrupts `van der Berg` and `ß` |
| Number/date inputs | Use `<input type="date">` (ISO wire value) and `type="text" inputmode="decimal"` parsed per locale | `<input type="number">` rejects comma decimals (`1,23`); `US` state dropdowns exclude global users |
| Script typography | Bundle `Noto Sans` subsets with `unicode-range` + metric overrides; set HTML `lang` for Han glyph variants (`U+9AA8`) | `letter-spacing` breaks Arabic cursive joins; synthetic bold degrades shaping; Thai/Lao need extra `line-height` |
| Visuals & RTL assets | Ship per-market maps/gestures/colors/calendars; keep text out of raster PNGs; mirror directional arrows via `--icon-flip` | Baking English UI text into PNGs; flipping clocks, calendars, logos, or QR codes |
| Legal/medical/safety | Flag regulated namespaces (`GDPR Art 12`, `EU 2011/83`, `MDR`, `Loi Toubon`, `CA §1632`, `PIPL`); require human review sign-off | Sending regulated copy or fixtures (`$1,234`, `John Smith`, `911`) unreviewed into MT pipelines |

## 3. Code snippets and verification checks

```ts
// Rich-text placeholders (FormatJS) and grapheme-safe truncation
intl.formatMessage(messages.termsConsent, {
  terms: (chunks) => <a href="/terms">{chunks}</a>,
});

const seg = new Intl.Segmenter(locale, { granularity: "grapheme" });
export const truncate = (text: string, max: number): string => {
  const clusters = [...seg.segment(text)].map((s) => s.segment);
  return clusters.length <= max ? text : clusters.slice(0, max - 1).join("") + "…";
};
```

```bash
msgfmt --check --check-format --statistics -o /dev/null locales/de/LC_MESSAGES/messages.po
msgattrib --translated --no-fuzzy --no-obsolete locales/de/LC_MESSAGES/messages.po -o -
```

See also [intl-bidi.md](intl-bidi.md) for RTL DOM mirroring and [intl-pluralization.md](intl-pluralization.md) for CLDR plural categories (`=0` vs `zero`, Slavic genitives).
