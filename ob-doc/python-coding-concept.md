---
tags: [python, qa]
---
# Python coding concepts

Part of [[python]].

## How does `return [line.strip() for line in lines if line.strip()]` work, and what is the long version?

*Asked: 2026-12-19*

It is a **list comprehension**: build a new list by looping over `lines`, keeping only the lines that are not blank, with surrounding whitespace removed.

Long version:

```python
result = []
for line in lines:
    stripped = line.strip()   # remove leading/trailing whitespace and "\n"
    if stripped:              # empty string "" is falsy, so blank lines are skipped
        result.append(stripped)
return result
```

How to read the one-liner, `[EXPRESSION for ITEM in ITERABLE if CONDITION]`:

| Part | Meaning |
| --- | --- |
| `for line in lines` | the loop |
| `if line.strip()` | the filter: keep only lines that are non-empty after stripping |
| `line.strip()` (first one) | the value that goes into the new list |

Key points:
- `strip()` returns a new string; it does not change the original.
- An empty string is falsy, so `if line.strip()` means "if anything is left after stripping".
- The one-liner calls `strip()` twice per line; the long version calls it once.

Example: `["  hello \n", "\n", "world"]` becomes `["hello", "world"]`.
