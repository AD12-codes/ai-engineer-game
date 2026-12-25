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
- A triple-quoted string keeps its line breaks, which matters if the text is later split into lines, as in the list comprehension entry at the top of this note.

## How does a list comprehension with `enumerate(zip(texts, vectors))` work?

*Asked: 2026-12-23*

```python
def build_records(texts: list[str], vectors: list[list[float]]) -> list[dict]:
    return [
        {"id": i, "text": text, "vector": vector}
        for i, (text, vector) in enumerate(zip(texts, vectors))
    ]
```

It pairs each text with its vector, numbers the pairs, and returns one dict per pair. It is the same list comprehension pattern as the first entry in this note, with a dict as the expression.

Long version:

```python
records = []
i = 0
for text, vector in zip(texts, vectors):
    records.append({"id": i, "text": text, "vector": vector})
    i += 1
return records
```

| Part | Meaning |
| --- | --- |
| `zip(texts, vectors)` | walks both lists together, giving `(texts[0], vectors[0])`, `(texts[1], vectors[1])`, ... |
| `enumerate(...)` | adds a counter starting at 0, giving `(0, (text, vector))`, `(1, (text, vector))`, ... |
| `for i, (text, vector) in ...` | unpacking: `i` gets the counter, and the parentheses split the inner pair into `text` and `vector` |
| `{"id": i, "text": text, "vector": vector}` | the dict built for each pair |

Key points:
- Type hints: `list[str]` is a list of strings, `list[list[float]]` is a list of vectors (each a list of floats), and `-> list[dict]` is the return type. Hints are not enforced at runtime.
- `zip` stops at the shorter list, so a length mismatch silently drops items. `zip(texts, vectors, strict=True)` raises an error instead.

Example: `build_records(["hi", "yo"], [[0.1, 0.2], [0.3, 0.4]])` returns `[{"id": 0, "text": "hi", "vector": [0.1, 0.2]}, {"id": 1, "text": "yo", "vector": [0.3, 0.4]}]`.

## What does `if __name__ == "__main__":` mean?

*Asked: 2026-12-23*

```python
if __name__ == "__main__":
    main()
```

It means "only call `main()` when this file is run directly, not when it is imported".

Python sets a variable called `__name__` in every file:

| How the file is used | Value of `__name__` |
| --- | --- |
| Run directly: `python app.py` | `"__main__"` |
| Imported: `import app` | `"app"` (the module name) |

Example, in `app.py`:

```python
def greet():
    return "hello"

def main():
    print(greet())

if __name__ == "__main__":
    main()
```

- `python app.py` prints `hello`.
- `from app import greet` in another file (or a test) gives access to `greet` without printing anything.

Key points:
- Importing a file runs all of its top-level code, so without the guard `main()` would run on every import.
- It is a convention, not a keyword. `main` is just an ordinary function name.
- Rough equivalent of `fn main()` in Rust, except Python needs the guard because any file can be both a script and a module.
