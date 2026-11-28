---
name: prototype
description: Use when running isolated UI prototyping spikes, generating divergent component variants, or rendering interactive browser picker harnesses. Don't use for production components (use frontend-design), UX audits (use ui-ux-review), CSS or spring animations (use ui-motion), React profiling (use react), or multi-task execution plans (use agent-planning).
---

# Prototyping variants

Explore divergent visual and interaction directions for a single UI component inside an isolated browser picker harness before promoting a winning variant to production.

<HARD-GATE>
Write-Target Boundary. Declare `PRO_VARIANT_ID` before Step 1. In Exploration branch, write only under `.agents/scratch/prototypes/$PRO_VARIANT_ID/`, `.agents/state/prototype/$PRO_VARIANT_ID/`, and the isolated preview route recorded in `$PRO_STATE_DIR/harness-path.txt`. Never modify production component files, application routing tables, or global build configs. In Promotion branch, migrate only the winning variant into production after recording user selection in `.agents/scratch/prototypes/$PRO_VARIANT_ID/PROTOTYPE_LOCK.md`.
</HARD-GATE>

## Modes

Declare the active branch before Step 1:
- **Exploration branch (default).** Run Steps 1 through 5 sequentially to scope, build, and verify 3 to 5 divergent variants inside an isolated picker harness.
- **Promotion branch (`keep <variant>`).** Skip directly to Step 6 to write `PROTOTYPE_LOCK.md`, migrate the winning component into production, and remove scratch surfaces.

## Reference quick routing

| Workflow domain | Reference module | Load trigger |
|---|---|---|
| Interactive picker harness | [references/picker.md](references/picker.md) | Always load in Step 4 and copy picker markup, styles, and keyboard handlers verbatim |

## Core rules

- Build every variant and the picker harness inside an isolated scratch route or standalone HTML file; never edit production components during exploration.
- Differentiate variants across layout, density, spatial hierarchy, or interaction cadence rather than swapping only color tints or filler text.
- Populate realistic domain copy, active states, and transitions under `300ms` using `transform` and `opacity` with `prefers-reduced-motion` fallbacks.
- Copy the picker component verbatim from `references/picker.md` without restyling it with project tokens.
- Confirm structural direction with a lightweight v0 skeleton before investing in complex interaction choreography.
- Delete the prototype route, harness, and losing variants upon promotion unless the user invokes `keep <variant>, leave the picker`.

## Workflow

Bind deterministic per-variant paths before Step 1 and reuse `PRO_VARIANT_ID` across all steps:

```zsh
PRO_VARIANT_ID="${PRO_VARIANT_ID:-<variant-id>}"
PRO_SCRATCH_DIR=".agents/scratch/prototypes/$PRO_VARIANT_ID"
PRO_STATE_DIR=".agents/state/prototype/$PRO_VARIANT_ID"
mkdir -p "$PRO_SCRATCH_DIR" "$PRO_STATE_DIR" .agents/state/prototype/locks
```

### Step 1. Scope and brief definition

If `$PRO_SCRATCH_DIR/spike-brief.md` exists (emitted by `brainstorming`), read `target_component`, `target_surface`, and `primary_job` verbatim and skip manual isolation. Otherwise select the single UI component with the highest interaction risk or ambiguity and state the component, target surface, and primary job in one declarative sentence under `# Brief` in `$PRO_SCRATCH_DIR/brief.md`.

Completion criterion. `$PRO_SCRATCH_DIR/brief.md` exists on disk with a single `# Brief` heading followed by one sentence matching `spike-brief.md` whenever present.

### Step 2. Technical and visual recon

Inspect the active codebase to capture UI framework, styling and motion packages, active tokens (spacing, radii, type scale, palette), and mounting container geometry. When no codebase exists, default to semantic HTML, system fonts, Zinc or Slate neutrals, and one accent color. Write findings to `$PRO_SCRATCH_DIR/inventory.json`.

Completion criterion. `$PRO_SCRATCH_DIR/inventory.json` exists on disk recording target stack, active design tokens, and mounting container constraints.

### Step 3. Direction and axis selection

Define 3 distinct directions (or 5 when invoked with `x5`), naming each direction (`Quiet`, `Editorial`, `Playful`, `Dense`) and pairing it with a mutually exclusive variation axis (density, hierarchy, cadence, or feedback). Write the direction spec to `$PRO_SCRATCH_DIR/directions.json`.

Completion criterion. `$PRO_SCRATCH_DIR/directions.json` exists on disk with 3 to 5 named directions on mutually exclusive axes.

### Step 4. Harness construction

Build the isolated preview surface (dedicated `/prototypes/<component-slug>` route in a dev server or standalone HTML file for static previews), record its exact filesystem path in `$PRO_STATE_DIR/harness-path.txt`, and embed markup, styles, and keyboard switching verbatim from `references/picker.md`. Render one full-size variant at a time with instant switching rather than thumbnail grids.

Completion criterion. `$PRO_STATE_DIR/harness-path.txt` exists on disk pointing to an existing harness file that embeds `references/picker.md` verbatim and renders one full-size variant per view.

### Step 5. Verification and review handoff

Cycle through every variant via mouse and keyboard to verify interactive states and confirm zero browser console errors. Write a trade-off table (`Variant`, `Axis`, `Best suited for`, `Trade-off`) plus the preview URL or file path and keyboard controls to `$PRO_SCRATCH_DIR/comparison.md`, then present it to the user and halt for selection.

Completion criterion. `$PRO_SCRATCH_DIR/comparison.md` exists on disk with distinct trade-offs for every variant, preview location, and confirmed zero console errors.

### Step 6. Variant promotion and cleanup (`Promotion` branch)

1. Write `$PRO_SCRATCH_DIR/PROTOTYPE_LOCK.md` containing `variant_id`, `selected_direction`, `selection_timestamp` (ISO 8601), `harness_path` (read from `$PRO_STATE_DIR/harness-path.txt`), and `files_to_promote`.
2. Copy `$PRO_SCRATCH_DIR/PROTOTYPE_LOCK.md` to `.agents/state/prototype/locks/$PRO_VARIANT_ID.md`.
3. Migrate the winning variant into production paths matching codebase conventions and design tokens.
4. Remove the harness file or directory recorded in `$PRO_STATE_DIR/harness-path.txt` and losing variants unless the user requested retention; keep `PROTOTYPE_LOCK.md` and its archived copy intact.

Completion criterion. `$PRO_SCRATCH_DIR/PROTOTYPE_LOCK.md` and `.agents/state/prototype/locks/$PRO_VARIANT_ID.md` exist with matching five-field content, and `test ! -e "$(cat "$PRO_STATE_DIR/harness-path.txt")"` exits with status `0` unless retention was explicitly requested.

## Invocation variants

| Invocation | Behavior |
| --- | --- |
| `<description>` | Run Steps 1 through 5 for 3 variants and halt for selection |
| `<description> x5` | Run Steps 1 through 5 for 5 variants and halt for selection |
| `riff <variant>` | Keep the harness and generate a new divergent round around the chosen variant |
| `keep <variant>` | Run Step 6 to promote the winner and delete the prototype surface |
| `keep <variant>, leave the picker` | Run Step 6 to promote the winner while retaining the prototype surface |

## Anti-patterns

| ID | Title | Pattern description | Why it fails | Concrete fix |
| --- | --- | --- | --- | --- |
| PRO-1 | Production mutation in spike | Edits live production components during exploration | Pollutes production tree with unapproved experiments | Confine exploration writes to `.agents/scratch/prototypes/` and `$PRO_STATE_DIR/harness-path.txt` |
| PRO-2 | Cosmetic-only variants | Varies only color swatches or copy across candidate variants | Fails to explore real layout or interaction trade-offs | Assign mutually exclusive structural or interaction axes in `directions.json` |
| PRO-3 | Dead placeholder controls | Ships buttons with no-op handlers or lorem ipsum text | Prevents meaningful ergonomics evaluation | Wire real domain copy and interactive states for every variant |
| PRO-4 | Restyled picker chrome | Modifies picker markup or theme colors to match project tokens | Breaks keyboard switching and conflates harness with component | Copy `references/picker.md` markup, styles, and handlers verbatim |
| PRO-5 | Unrecorded promotion | Integrates a variant without writing `PROTOTYPE_LOCK.md` | Breaks `brainstorming` handoff and audit traceability | Write `$PRO_SCRATCH_DIR/PROTOTYPE_LOCK.md` and copy to `.agents/state/prototype/locks/` |
| PRO-6 | Leaked scratch harness | Leaves prototype routes or scratch imports inside production bundles | Ships dead dev surfaces and bloats production builds | Delete the path recorded in `$PRO_STATE_DIR/harness-path.txt` during Step 6 |

## Boundary isolation

Confine prototype exploration strictly to scratch directories and the isolated preview path in `$PRO_STATE_DIR/harness-path.txt`. Never inject external CLI harnesses, patch host CSP headers, or commit prototype dependencies into production bundles.

## Quick audit checklist

| Check | Passing condition |
| --- | --- |
| Isolation | Zero prototype imports or scratch routes inside production files |
| Divergent axes | `$PRO_SCRATCH_DIR/directions.json` defines 3 to 5 mutually exclusive axes |
| Picker fidelity | Harness copies `references/picker.md` markup, CSS, and keyboard handlers verbatim |
| Motion bounds | Variant transitions stay under `300ms` on `transform` and `opacity` with reduced-motion support |
| Lock and cleanup | `PROTOTYPE_LOCK.md` archived in `.agents/state/prototype/locks/` and harness removed post-promotion |
