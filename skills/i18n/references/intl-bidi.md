# Bidirectional text and RTL layout

UAX #9 logical ordering, isolation controls, CSS logical properties, mirroring rules, platform layout APIs, and Trojan Source sanitization.

## 1. UAX #9 logical order, isolation, and logical CSS

Store and process text exclusively in logical reading order; let the layout engine reorder glyphs visually per line. Neutrals (`+`, `@`, `,`, `.`, `/`) adopt the paragraph direction unless isolated (`W2`, `W4`, `N1/N2`), causing `+972-3-1234567` or trailing commas in RTL paragraphs to jump visually unless isolated.

| Physical rule | Logical replacement | Notes |
| --- | --- | --- |
| `margin-left` / `margin-right` | `margin-inline-start` / `margin-inline-end` | Shorthands `margin-inline` and `margin-block` |
| `padding-left` / `padding-right` | `padding-inline-start` / `padding-inline-end` | Tailwind `ps-*`, `pe-*`, `ms-*`, `me-*` (never `space-x-*`) |
| `border-left` / `border-right` | `border-inline-start` / `border-inline-end` | Radii `border-start-start-radius` and `border-end-end-radius` |
| `left` / `right`, `top` / `bottom` | `inset-inline-start` / `inset-inline-end`, `inset-block-*` | `position: absolute; left: 0` never flips in RTL |
| `width` / `height` | `inline-size` / `block-size` | Pairs with `min-inline-size` / `max-block-size` |
| `text-align: left` / `float: left` | `text-align: start` / `float: inline-start` | Paired with `clear: inline-start` and `resize: inline` |

Platform equivalents follow the same logical rule, such as Android (`marginStart`/`End`, `Gravity.START`, `android:autoMirrored`), Flutter (`EdgeInsetsDirectional`, `AlignmentDirectional`), SwiftUI/UIKit (`leading`/`trailing`, `flipsForRightToLeftLayoutDirection`), and React Native (`marginStart`/`end`, `I18nManager.isRTL`).

## 2. BiDi controls, mirroring, and common pitfalls

| Trap | Why it fails | Concrete fix |
| --- | --- | --- |
| `<span dir="ltr">` on tokens | `unicode-bidi` defaults to `normal` without isolating neutrals | Wrap phones, URLs, IDs, emails in `<bdi dir="ltr">` or `unicode-bidi: isolate` |
| Missing isolation on user text | Strong RTL first character flips surrounding punctuation | Wrap untrusted names/comments in `<bdi>` or `unicode-bidi: plaintext` (`dir="auto"`) |
| Generating `LRE/RLE/PDF/LRO/RLO` | Deprecated in Unicode 6.3; unbalanced codes leak paragraph scope | Emit `LRI`/`RLI`/`FSI`/`PDI` (`U+2066..U+2069`) or HTML markup; never use `<bdo>` on data |
| Reversing DOM or `row-reverse` | Breaks screen reader order, keyboard tab sequence, and copy-paste | Keep logical DOM order and set explicit `dir="rtl"` or `dir="ltr"` on `<html>` |
| `translateX(-100%)` animations | Transforms use physical axes and ignore `dir="rtl"` | Author direction-aware keyframes or animate `inset-inline-start` |
| Mirroring non-directional icons | Flips clocks, play buttons, checkmarks, logos, and time-series charts | Mirror arrows, chevrons, undo/redo, steppers via `scaleX(-1)` on icon node only |
| Testing RTL by reversing Latin | Latin stays `L` class and masks neutral, digit, and line-wrap bugs | Test with real Arabic/Hebrew strings embedding Latin, digits, URLs, `+`, `@` |
| Unfiltered bidi controls in input | Trojan Source (CVE-2021-42574) spoofs rendered code, logs, filenames | Strip `U+202A..U+202E` and `U+2066..U+2069` at ingestion; validate `dir` in `{ltr, rtl, auto}` |

## 3. Markup, CSS, and Trojan Source sanitization

```html
<!-- Isolate LTR tokens and untrusted user display names inside RTL paragraphs -->
<p dir="rtl">تم الشحن <bdi dir="ltr">+972-3-1234567</bdi> أمس.</p>
<p dir="rtl">المرجع <span dir="ltr" style="unicode-bidi: isolate">INV-2024-0042</span>.</p>
<p>المستخدم <bdi>@user</bdi> علّق على المنشور.</p>
```

```css
.drawer { position: fixed; inset-block: 0; inset-inline-end: 0; }
.icon-directional { transform: scaleX(var(--icon-flip, 1)); }
:root[dir="rtl"] { --icon-flip: -1; }
```

```python
import unicodedata

DANGEROUS_BIDI = {"LRE", "RLE", "PDF", "LRO", "RLO", "LRI", "RLI", "FSI", "PDI"}

def strip_bidi_controls(text: str) -> str:
    return "".join(ch for ch in text if unicodedata.bidirectional(ch) not in DANGEROUS_BIDI)
```

```go
import (
    "strings"
    "unicode"
    "golang.org/x/text/secure/bidirule"
)

func safeBidi(s string) bool { return bidirule.ValidString(s) }
func stripBidiControls(s string) string {
    return strings.Map(func(r rune) rune {
        if unicode.Is(unicode.Bidi_Control, r) { return -1 }
        return r
    }, s)
}
```
