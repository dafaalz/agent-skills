# Rule grafting recipes and templates

Structured templates for grafting failure protections into agent skills.

## Template 1. Named anti-pattern entry

Use this structure when adding failure modes to catalogue skills such as `frontend-design` or `ui-ux-review`.

```markdown
### The [descriptive lowercase kebab or noun title]

[1 to 2 sentences describing the exact code, attribute, or CSS pattern that produces the defect.]

**Why it fails.** [Mechanical explanation describing how the browser engine, screen reader, or runtime misinterprets the syntax, along with the user-visible defect.]

**Fix.** [Exact imperative instruction paired with the required code snippet, CSS utility, or formula.]
```

### Concrete example

```markdown
### The indented whitespace-pre bubble

Placing newlines and indentation spaces inside JavaScript template literals that render inside elements styled with `whitespace-pre-wrap` or `whitespace-pre-line`.

**Why it fails.** The browser renders source-code indentation spaces and leading newlines literally. A one-word string expands into a massive multi-line box with horizontal offset.

**Fix.** Never separate opening and closing HTML tags with source newlines when wrapping dynamic text in `whitespace-pre-*`. Write `>${escapedText}<` flush against tag boundaries, or sanitize output with `.trim()`.
```

---

## Template 2. Execution invariant entry

Use this structure when adding hard prohibitions and guards to procedural skills like `ui-motion`, `executing-plans`, or `systematic-debugging`.

```markdown
N. **[Gerund action naming the guardrail].** Never [prohibited action] on [target scope or condition]. [Direct rationale explaining the failure or crash]. [Required positive action on the same line, naming exact tokens, flags, or parameters].
```

### Concrete example

```markdown
5. **Animating bulk historical data during initial load.** Never bind entrance animations to message histories or bulk collection renders. Render historical logs instantly without motion, and gate animations behind reactive flags (`isNew: boolean`) for live events.
```

---

## Template 3. Seam hunting and defect category entry

Use this structure when updating audit playbooks or inspection tables.

```markdown
- [Specific UI component or event] [failure verb phrase] without [required protective mechanism]. Apply [exact CSS utility or transition parameters] before [state mutation or DOM teardown].
```

### Concrete example

```markdown
- Ephemeral activity indicators (typing indicators, streaming status pills) unmounting abruptly without exit choreography. Apply fade and translateY exit before DOM removal.
```

---

## Template 4. Five-column anti-pattern row

Use this schema when appending a recurring failure class to `## Anti-patterns` in `SKILL.md` (zero pipe characters inside cells):

```markdown
| <PREFIX>-<N> | <Short defect title> | <Observable trigger or bad action> | <Concrete runtime or audit failure> | <Required positive action or command> |
```

---

## Template 5. `<HARD-GATE>` boundary clause

Use this structure when adding a non-negotiable write, execution, or secret-handling boundary inside `<HARD-GATE>`:

```markdown
<Boundary Name>. <Explicit allowed targets or preconditions>. Never <prohibited mutation or secret leak>; <required safe alternative or rollback step>.
```

---

## Template 6. Step 1 `incident-log.json` entry

Use this JSON schema in Step 1 (`$RTS_RUN_DIR/incident-log.json`) before mapping target skills in Step 2 (`target-resolution.json`):

```json
[
  {
    "incident_id": "INC-01",
    "category": "verification-gap",
    "trigger": "Concrete failing command or user correction snippet",
    "root_cause": "Missing invariant or script drift mechanism",
    "evidence_ref": "file.ext:line or turn index"
  }
]
```
