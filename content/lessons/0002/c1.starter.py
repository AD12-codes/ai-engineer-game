# Lesson 2, challenge 1: the plumbing of embed.py, without a file or a model.
# Replace each `raise` with one list comprehension.


def parse_sentences(text: str) -> list[str]:
    """One stripped item per line of `text`, skipping blank lines."""
    raise NotImplementedError("split the text into lines, strip each, drop the empty ones")


def fake_embed(texts: list[str]) -> list[list[float]]:
    """A stand-in model: [length, number of spaces, 1.0] for each text."""
    raise NotImplementedError("one three-float list per text")


def build_records(texts: list[str], vectors: list[list[float]]) -> list[dict]:
    """Pair each text with its vector: {"id": i, "text": text, "vector": vector}."""
    raise NotImplementedError("walk texts and vectors in step, with a counter")
