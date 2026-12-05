# Interface copy, clarity, and microcopy

Rewrite unclear interface text so users understand what happened, what matters, and what to do next while keeping product terminology, factual claims, and brand voice consistent.

## 1. Audit the interaction path

Read the entire user path rather than isolated strings. Flag these defects:
- **Ambiguous nouns and verbs.** Actions or labels whose outcome is hidden behind vague words.
- **Internal jargon.** System plumbing terminology (`Webhook payload`, `Primary key`, socket codes) exposed to end users.
- **Missing consequences or recovery.** Confirmations or failures without impact scope, timing, or next steps.
- **Redundant headers and intros.** Supporting text that merely repeats the heading instead of adding decision context, or philosophical manifestos, stacked adjectives before every noun, and fourth-wall design comments.
- **Spec-led headings and fragmented typography.** Headings (`<h1>` to `<h3>`) leading with raw numbers or specs (`"256 GB RAM Tier"`) instead of user benefits (`"Instant local reasoning"`), `<br><em>` italic headline splits, or em-dashes and spaced en-dashes inside generated HTML/JS copy (preserve user-supplied text verbatim).
- **Broken wrapping and translation fit.** Copy that clips at 320px or under 200% zoom, or splits sentences across fragile UI concatenations.
- **Mismatched emotional tone.** Jokes on payment failures, deletions, access loss, or security blocks.

For each UI state, establish the single fact the user needs right now, the primary next action, supporting decision context, and the appropriate tone for the user stress level.

## 2. Rewrite rules by function

### Action labels and navigation
- Open triggers with specific outcome verbs ("Save changes", "Delete repository", "Invite member", "Export CSV") rather than generic verbs ("Submit", "Click here", "OK", "Yes").
- Maintain lexical cohesion across the flow ("Publish" pairs with "Published", "Archive" pairs with "Archived"; never mix "Edit", "Modify", and "Update" for the same operation).
- Match destructive confirmation titles and primary buttons verbatim ("Delete project?" pairs with "Delete project", not "Confirm"). Prefer instant execution with a 5 to 10s undo toast when recovery is safe.

### Forms and validation
- Pair every input with a persistent visible `<label>` element; reserve `placeholder` strictly for formatting examples (`+1 555-0100`).
- Place format rules and eligibility constraints up front before submission, explaining why data is requested only when non-obvious.
- Write supportive, actionable validation messages linked via `aria-describedby` directly below the field ("Enter a valid email address, such as name@example.com", never "You entered an invalid email").

### Errors, loading, empty, and success states
- **Errors.** Answer what failed, why (when known and helpful), and how to recover or what alternative remains, without surfacing raw database errors or stack traces.
- **Loading.** Name the actual operation and surface determinate progress when available rather than fabricated percentages.
- **Empty states.** Distinguish first use (explain section purpose plus primary create CTA), filtered no-results (offer query hints plus one-click filter reset), missing permissions, and fetch failures.
- **Success and helper copy.** Keep routine confirmations brief, write helper text to answer an implicit question rather than restate the label, and put uncommon details behind progressive disclosure.

## 3. Localization and verification

- Author complete translatable sentences instead of string concatenation fragments so translators can reorder variables safely.
- Keep screen-reader accessible names aligned with visible button labels and outcomes (`alt=""` on purely decorative media).
- Verify comprehension without insider knowledge, scanability at target widths and 200% zoom, long user names, pluralization, and announced live-region updates (`role="status"` or `aria-live="polite"`).

## 4. Microcopy quality matrix

| Element | Requirement | Failing example | Passing example |
| --- | --- | --- | --- |
| Primary action | Verb-first, specific outcome | "Submit" or "Click here" | "Create organization" |
| Destructive action | Explicit consequence matching dialog | "OK" or "Confirm" | "Delete database permanently" |
| Validation error | Direct recovery guidance | "Invalid format" | "Enter an 8-character alphanumeric code" |
| Password helper | Persistent requirement checklist | Hidden inside placeholder | Visible list checking off in real time |
| Empty collection | Instructive onboarding or reset CTA | Blank white table area | "No active projects. Create your first project." |
