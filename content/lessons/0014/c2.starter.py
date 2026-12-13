# Lesson 14, challenge 2: reciprocal rank fusion.
# Replace the NotImplementedError with your code. Keep the signature.
from collections import defaultdict


def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal rank fusion. Each ranking is a list of ids, best first.

    Returns (id, score) pairs, highest score first; ties are ordered by id.
    """
    raise NotImplementedError("add 1 / (k + rank) for every id in every ranking, then sort")
