# Text overflow and expansion resilience

CSS wrapping, flex/grid shrink bounds, and 30% to 40% container expansion rules across scripts.

## Text overflow and wrapping

```css
/* Single line with ellipsis */
.truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Multi-line clamp (allow growth for legal copy and errors) */
.line-clamp { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }

/* Allow wrapping */
.wrap { word-wrap: break-word; overflow-wrap: break-word; hyphens: auto; }
```

Flex and grid children require explicit zero minimum bounds so translated labels do not push layouts off-screen:

```css
.flex-item { min-width: 0; overflow: hidden; }
.grid-item { min-width: 0; min-height: 0; }
```

Responsive sizing rules:
- Use `clamp()` for fluid typography and verify scaling up to 200% zoom.
- Maintain at least 16px body text on mobile so iOS Safari does not auto-zoom focused inputs (14px only for genuinely secondary labels).
- Let buttons, badges, and table cells grow with content rather than fixing pixel widths.

## Internationalization (i18n) expansion and formatting

Reserve 30% to 40% expansion margin for German and Finnish builds and avoid fixed container widths:

```jsx
// Bad: Assumes short English text
<button className="w-24">Submit</button>

// Good: Adapts to content
<button className="px-4 py-2">Submit</button>
```

Use CSS logical properties and UTF-8 across CJK, Cyrillic, Arabic, and multi-byte emoji inputs:

```css
margin-inline-start: 1rem;
padding-inline: 1rem;
border-inline-end: 1px solid;
[dir="rtl"] .arrow { transform: scaleX(-1); }
```

Always pair explicit `Intl` formatters and ICU message catalogs instead of English string interpolation:

```javascript
new Intl.DateTimeFormat('en-US').format(date);
new Intl.DateTimeFormat('de-DE').format(date);
new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(1234.56);

// Bad: Assumes English pluralization
`${count} item${count !== 1 ? 's' : ''}`

// Good: Uses ICU plural catalog
t('items', { count })
```
