# Defense-in-depth validation

## Overview

When fixing a bug caused by invalid data, adding validation at one location can still be bypassed by alternate callers, refactoring, or mocks.

Core principle. Validate at every layer data passes through so the defect becomes structurally impossible.

## Why multiple layers matter

Single checks catch localized caller errors; layered validation prevents invalid state across callers, domain logic, environment boundaries, and diagnostics:
- Entry validation rejects bad external inputs early.
- Business logic checks protect core invariants across call paths.
- Environment guards block destructive side effects in unsafe contexts.
- Instrumentation captures state traces when higher guards fail.

## The four layers

### Layer 1. Entry point validation

Reject malformed or missing input immediately at the API boundary (`Purpose.` validate inputs before execution):

```typescript
function createProject(name: string, workingDirectory: string) {
  if (!workingDirectory || workingDirectory.trim() === '') {
    throw new Error('workingDirectory cannot be empty');
  }
  if (!existsSync(workingDirectory)) {
    throw new Error(`workingDirectory does not exist: ${workingDirectory}`);
  }
  if (!statSync(workingDirectory).isDirectory()) {
    throw new Error(`workingDirectory is not a directory: ${workingDirectory}`);
  }
}
```

### Layer 2. Business logic validation

Confirm downstream collaborators receive valid domain data (`Purpose.` protect internal domain invariants):

```typescript
function initializeWorkspace(projectDir: string, sessionId: string) {
  if (!projectDir) {
    throw new Error('projectDir required for workspace initialization');
  }
}
```

### Layer 3. Environment guards

Prevent hazardous side effects under test or non-production environments (`Purpose.` block destructive execution outside safe sandboxes):

```typescript
async function gitInit(directory: string) {
  if (process.env.NODE_ENV === 'test') {
    const normalized = normalize(resolve(directory));
    const tmpDir = normalize(resolve(tmpdir()));

    if (!normalized.startsWith(tmpDir)) {
      throw new Error(
        `Refusing git init outside temp dir during tests: ${directory}`
      );
    }
  }
}
```

### Layer 4. Debug instrumentation

Capture caller stack and path context before hazardous execution (`Purpose.` preserve forensic traces):

```typescript
async function gitInit(directory: string) {
  const stack = new Error().stack;
  logger.debug('About to git init', {
    directory,
    cwd: process.cwd(),
    nodeEnv: process.env.NODE_ENV,
    stack,
  });
}
```

## Applying the pattern

1. **Trace the data flow.** Identify where the bad value originates and where downstream callers consume it.
2. **Map all checkpoints.** List every boundary the data crosses.
3. **Add validation at each layer.** Guard entry points, business logic, environments, and diagnostics.
4. **Test each layer independently.** Bypass Layer 1 in tests to prove Layer 2 and Layer 3 still hold.

## Example from debugging session

Observed failure where empty `projectDir` triggered `git init` inside the source workspace:
1. Test fixture setup initialized `tempDir` as an empty string before `beforeEach`.
2. `Project.create(name, '')` forwarded the empty string.
3. `WorkspaceManager.createWorkspace('')` ran `git init` inside `process.cwd()`.

Four validation layers added:
- **Layer 1.** `Project.create()` rejects empty, missing, or non-directory paths.
- **Layer 2.** `WorkspaceManager` validates non-empty `projectDir`.
- **Layer 3.** `WorktreeManager` refuses `git init` outside `tmpdir` when `NODE_ENV` is `test`.
- **Layer 4.** Stack trace debug logging runs immediately before `git init`.

Result. All 1847 tests passed and alternate code paths or mocks could no longer trigger source-tree initialization.
