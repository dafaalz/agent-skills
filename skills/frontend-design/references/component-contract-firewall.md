# Component-Contract Firewall

## Scope
This firewall applies to automated styling passes over React and Next.js component trees. It is a **policy contract**, not a proven compiler invariant. The linter below enforces the contract on `.jsx`, `.tsx`, and `.js` files via a Python standard library tokenizer; it does not perform full JSX AST parsing.

## Forbidden mutation targets
A styling pass MUST NOT modify any of the following in a component file:
- `on[A-Z]\w*` (event handler props like `onClick`, `onChange`, `onSubmit`).
- `aria-\w+` / `role` / `tabIndex` (accessibility attributes).
- `use[A-Z]\w*` hook return values or hook declarations (`useState`, `useEffect`).
- JSX text nodes (non-whitespace text between `>` and `<`).
- `props.` access on any identifier not explicitly allowlisted as `className`, `style`, or `data-*`.

## Linter implementation (Python 3.10 stdlib only)

```python
import io
import re
import sys

FORBIDDEN_ATTR = re.compile(
    r"(on[A-Z]\w*|aria-\w+|role|tabIndex|use[A-Z]\w*)\s*="
)
FORBIDDEN_PROP = re.compile(r"\bprops\.(?!className\b|style\b|data-)")
JSX_TEXT = re.compile(r">\s*[A-Za-z][^<>{}]{2,}\s*<")

def lint_file(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    violations = []
    for match in FORBIDDEN_ATTR.finditer(src):
        violations.append(f"{path}:{_lineno(src, match.start())}: forbidden attr mutation: {match.group(0)!r}")
    for match in FORBIDDEN_PROP.finditer(src):
        violations.append(f"{path}:{_lineno(src, match.start())}: forbidden prop access: {match.group(0)!r}")
    for match in JSX_TEXT.finditer(src):
        violations.append(f"{path}:{_lineno(src, match.start())}: JSX text mutation: {match.group(0)!r}")
    return violations

def _lineno(src: str, pos: int) -> int:
    return src.count("\n", 0, pos) + 1

if __name__ == "__main__":
    import glob
    paths = sys.argv[1:] or glob.glob("**/*.tsx", recursive=True) + glob.glob("**/*.jsx", recursive=True)
    all_v = []
    for p in paths:
        all_v.extend(lint_file(p))
    if all_v:
        print("\n".join(all_v))
        sys.exit(1)
    print("firewall: no violations")
```

## Known limitations
This linter is lexical, not semantic. It cannot distinguish a styling pass from a logic pass when the same identifier is shared across concerns. Any finding that relies on this linter must be tagged `[measured]` only if the violation is a literal regex match; otherwise it must be tagged `[inferred]` and routed to the advisory channel.
