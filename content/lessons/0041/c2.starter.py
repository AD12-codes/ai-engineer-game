"""Lesson 41, challenge 2: week 3 from memory.

Fuse two rankings (lesson 14), then score the result against a golden set (lesson 13).
"""
from collections import defaultdict


def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal rank fusion. Each ranking is a list of ids, best first."""
    raise NotImplementedError("add 1 / (k + rank) per list, ranks from 1; sort by score, then id")


def first_relevant_rank(ids: list[str], relevant: set[str]) -> int | None:
    """1-based position of the first id that is in `relevant`, or None."""
    raise NotImplementedError("enumerate from 1 and return at the first hit")


def recall_at_k(ranks: list[int | None], k: int) -> float:
    """Share of questions whose first relevant result is in the top k."""
    raise NotImplementedError("count the ranks that are not None and at most k; divide by all questions")


def mrr(ranks: list[int | None]) -> float:
    """Mean reciprocal rank: 1 / rank per question, 0 for a miss."""
    raise NotImplementedError("sum 1 / rank over the hits; divide by all questions")


def evaluate(questions: list[dict], mode: str, k: int = 5) -> dict:
    """Score one retrieval mode ("vector" or "hybrid") on a golden set.

    Returns {"n": int, "recall": float, "mrr": float, "misses": list[str]}.
    """
    raise NotImplementedError("build each question's ranked ids for the mode, then use the three functions above")
