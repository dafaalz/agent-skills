# Root cause tracing

## Overview

Bugs often surface deep inside the call stack (`git init` running in the wrong directory, files created in unintended folders, or database handles opened against wrong paths). Fixing at the crash site treats a symptom rather than the trigger.

Core principle. Trace backward through the call chain until identifying the originating trigger, then fix at the source.

## When to use

```dot
digraph when_to_use {
    "Bug appears deep in stack?" [shape=diamond];
    "Can trace backwards?" [shape=diamond];
    "Fix at symptom point" [shape=box];
    "Trace to original trigger" [shape=box];
    "BETTER: Also add defense-in-depth" [shape=box];

    "Bug appears deep in stack?" -> "Can trace backwards?" [label="yes"];
    "Can trace backwards?" -> "Trace to original trigger" [label="yes"];
    "Can trace backwards?" -> "Fix at symptom point" [label="no - dead end"];
    "Trace to original trigger" -> "BETTER: Also add defense-in-depth";
}
```

Use when errors surface deep in execution, stack traces span long call chains, origin of bad inputs is unclear, or isolated tests pollute shared directories.

## The tracing process

### 1. Observe the symptom

```text
Error: git init failed in /path/to/project/packages/core
```

### 2. Find immediate cause

Identify the exact call triggering the fault:

```typescript
await execFileAsync('git', ['init'], { cwd: projectDir });
```

### 3. Trace backward through callers

```text
WorktreeManager.createSessionWorktree(projectDir, sessionId)
  -> called by Session.initializeWorkspace()
  -> called by Session.create()
  -> called by test at Project.create()
```

### 4. Inspect passed values

Empty string `projectDir = ''` passed to `cwd` falls back to `process.cwd()`, resolving to the project repository root.

### 5. Find original trigger

Locate where the invalid value originated:

```typescript
const context = setupCoreTest(); // Returns { tempDir: '' }
Project.create('name', context.tempDir); // Accessed before beforeEach
```

## Adding stack traces

When manual inspection stops short, instrument immediately before the failing operation:

```typescript
async function gitInit(directory: string) {
  const stack = new Error().stack;
  console.error('DEBUG git init:', {
    directory,
    cwd: process.cwd(),
    nodeEnv: process.env.NODE_ENV,
    stack,
  });

  await execFileAsync('git', ['init'], { cwd: directory });
}
```

Use `console.error()` in tests rather than application loggers that test runners may suppress. Capture stack traces to isolate the failing test file and line number:

```bash
npm test 2>&1 | grep 'DEBUG git init'
```

## Finding which test causes pollution

When tests leave unwanted files or state behind, bisect using `scripts/find-polluter.sh`:

```bash
./scripts/find-polluter.sh '.git' 'src/**/*.test.ts'
```

The script executes matching test files one by one and stops at the first file producing `<file_to_check>`.

## Real example (empty `projectDir`)

Observed symptom where `.git` appeared inside `packages/core/`:
1. `git init` ran in `process.cwd()` because `cwd` was empty.
2. `WorktreeManager` and `Session.create()` forwarded empty `projectDir`.
3. Top-level test setup read `context.tempDir` before `beforeEach` populated it.
4. Replacing the field with a throwing getter fixed the root trigger, paired with four defense-in-depth layers (`Project.create()` validation, `WorkspaceManager` guard, `NODE_ENV=test` `tmpdir` guard, and pre-init stack logging) across 1847 passing tests.

## Key principle

```dot
digraph principle {
    "Found immediate cause" [shape=ellipse];
    "Can trace one level up?" [shape=diamond];
    "Trace backwards" [shape=box];
    "Is this the source?" [shape=diamond];
    "Fix at source" [shape=box];
    "Add validation at each layer" [shape=box];
    "Bug impossible" [shape=doublecircle];
    "NEVER fix just the symptom" [shape=octagon, style=filled, fillcolor=red, fontcolor=white];

    "Found immediate cause" -> "Can trace one level up?";
    "Can trace one level up?" -> "Trace backwards" [label="yes"];
    "Can trace one level up?" -> "NEVER fix just the symptom" [label="no"];
    "Trace backwards" -> "Is this the source?";
    "Is this the source?" -> "Trace backwards" [label="no - keeps going"];
    "Is this the source?" -> "Fix at source" [label="yes"];
    "Fix at source" -> "Add validation at each layer";
    "Add validation at each layer" -> "Bug impossible";
}
```

Trace backward to the originating trigger rather than patching only where an exception throws. Log environment variables, `cwd`, and `new Error().stack` via `console.error()` right before hazardous operations rather than after failure.
