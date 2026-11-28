# Codebase design recipes

<!-- rule-id: CBD-EVENT-ORDERING -->
### Two-tier composite event and prop ordering

1. **Invariant gates first.** When `disabled` or `readOnly` is active, block activation and mutations (including `onPointerDown` for Radix triggers) before invoking consumer callbacks.
2. **Cancellable actions second.** Extract consumer callbacks (`const { onKeyDown: consumerOnKeyDown, ...rest } = props;`), invoke `consumerOnKeyDown?.(e)`, return early if `e.defaultPrevented`, then run internal default behavior.
3. **Deterministic prop spread.** Place `{...rest}` before internal `data-slot`, `aria-*`, and composed event bindings so consumer props cannot clobber slot contracts or handlers.
