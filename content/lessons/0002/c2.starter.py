# Lesson 2, challenge 2: check embeddings.json the way its reader will see it.
import json


def same_dimensions(vectors: list[list[float]]) -> bool:
    """True when every vector is as long as the first one (and for an empty list)."""
    raise NotImplementedError("all(...) with a comprehension inside")


def summarise(json_text: str) -> tuple[int, int]:
    """Return (number of records, dimensions), or raise ValueError for a bad file."""
    raise NotImplementedError("parse the text, check it, return the two counts")
