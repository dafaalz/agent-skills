# Condition-based waiting

## Overview

Flaky tests often guess at timing with arbitrary delays. This creates race conditions where tests pass on fast machines but fail under load or in CI.

Core principle. Wait for the actual condition you care about, not a guess about how long it takes.

## When to use

```dot
digraph when_to_use {
    "Test uses setTimeout/sleep?" [shape=diamond];
    "Testing timing behavior?" [shape=diamond];
    "Document WHY timeout needed" [shape=box];
    "Use condition-based waiting" [shape=box];

    "Test uses setTimeout/sleep?" -> "Testing timing behavior?" [label="yes"];
    "Testing timing behavior?" -> "Document WHY timeout needed" [label="yes"];
    "Testing timing behavior?" -> "Use condition-based waiting" [label="no"];
}
```

Use when:
- Tests have arbitrary delays (`setTimeout`, `sleep`, `time.sleep()`).
- Tests fail intermittently under load.
- Tests time out when executed in parallel.
- Waiting for async operations to settle.

Do not use when testing actual timing behavior (such as debounce or throttle intervals); document why any intentional timeout is required.

## Core pattern

```typescript
// BEFORE: Guessing at timing
await new Promise(r => setTimeout(r, 50));
const result = getResult();
expect(result).toBeDefined();

// AFTER: Waiting for condition
await waitFor(() => getResult() !== undefined);
const result = getResult();
expect(result).toBeDefined();
```

## Quick patterns

| Scenario | Pattern |
| --- | --- |
| Wait for event | `waitFor(() => events.find(e => e.type === 'DONE'))` |
| Wait for state | `waitFor(() => machine.state === 'ready')` |
| Wait for count | `waitFor(() => items.length >= 5)` |
| Wait for file | `waitFor(() => fs.existsSync(path))` |
| Complex condition | `waitFor(() => obj.ready && obj.value > 10)` |

## Implementation

Generic polling helper:

```typescript
async function waitFor<T>(
  condition: () => T | undefined | null | false,
  description: string,
  timeoutMs = 5000
): Promise<T> {
  const startTime = Date.now();

  while (true) {
    const result = condition();
    if (result) return result;

    if (Date.now() - startTime > timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }

    await new Promise(r => setTimeout(r, 10)); // Poll every 10ms
  }
}
```

See `examples/condition-based-waiting-example.ts` for complete domain-specific helpers (`waitForEvent`, `waitForEventCount`, `waitForEventMatch`) from a debugging session.

## Common mistakes

- **Polling too fast (`setTimeout(check, 1)`).** Wastes CPU cycles; poll at a `10ms` interval instead.
- **No timeout bound.** Loops forever if condition never holds; always include `timeoutMs` with a clear error message.
- **Stale cached data.** Reads captured values outside the loop; call getters inside the polling callback for fresh state.

## When an arbitrary timeout is valid

```typescript
// Tool ticks every 100ms; verify two ticks of partial output
await waitForEvent(manager, 'TOOL_STARTED'); // Wait for triggering condition first
await new Promise(r => setTimeout(r, 200));   // Wait for timed interval afterward
```

Requirements:
1. Wait for the triggering condition first.
2. Base the wait on a known interval rather than a blind guess.
3. Add a brief comment explaining why the timed interval is necessary.

## Real-world impact

Session benchmark (2025-10-03) fixed 15 flaky tests across 3 files:
- Pass rate increased from 60% to 100%.
- Execution time dropped by 40% with zero race-condition flakes.
