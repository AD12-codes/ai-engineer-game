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

## How do I write a long string that spans multiple lines?

*Asked: 2026-12-23*

A normal `"..."` string must end on the same line it starts. A line break inside it raises `SyntaxError: unterminated string literal`.

Option 1, triple quotes (line breaks in the code become `\n` in the string):

```python
text: str = """The opener hit the first ball for six. Rain stopped play after the tenth over.
The umpire asked for a review. Soak the dal for thirty minutes before cooking."""
```

Option 2, parentheses with adjacent strings (Python joins them into one string with no line breaks):

```python
text: str = (
    "The opener hit the first ball for six. "
    "Rain stopped play after the tenth over. "
    "The umpire asked for a review."
)
```

Key points:
- With option 2, keep a trailing space inside each piece, otherwise sentences get glued together.
- Do not name a variable `str`. It shadows the built-in `str` type, so `str(5)` or a later `: str` annotation breaks. Use a name like `text`.
- A triple-quoted string keeps its line breaks, which matters if the text is later split into lines, as in [[#How does `return [line.strip() for line in lines if line.strip()]` work, and what is the long version?|the list comprehension entry]].
