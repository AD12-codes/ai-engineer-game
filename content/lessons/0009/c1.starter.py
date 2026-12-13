# Lesson 9, challenge 1: pass one of the chunker.
SEPARATORS = ["\n\n", "\n", ". ", " "]


def split_recursive(text: str, max_chars: int, separators: list[str]) -> list[str]:
    """Split text into pieces of at most max_chars, preferring the earliest separator."""
    raise NotImplementedError("two base cases first, then split on separators[0] and recurse with the rest")
