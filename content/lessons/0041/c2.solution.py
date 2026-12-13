"""Lesson 41, challenge 2: week 3 from memory."""
from collections import defaultdict


def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal rank fusion. Each ranking is a list of ids, best first."""
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            scores[item_id] += 1 / (k + rank)
    return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))


def first_relevant_rank(ids: list[str], relevant: set[str]) -> int | None:
    """1-based position of the first id that is in `relevant`, or None."""
    for rank, item_id in enumerate(ids, start=1):
        if item_id in relevant:
            return rank
    return None


def recall_at_k(ranks: list[int | None], k: int) -> float:
    """Share of questions whose first relevant result is in the top k."""
    return sum(1 for rank in ranks if rank is not None and rank <= k) / len(ranks)


def mrr(ranks: list[int | None]) -> float:
    """Mean reciprocal rank: 1 / rank per question, 0 for a miss."""
    return sum(1 / rank for rank in ranks if rank is not None) / len(ranks)


def evaluate(questions: list[dict], mode: str, k: int = 5) -> dict:
    """Score one retrieval mode ("vector" or "hybrid") on a golden set."""
    ranks = []
    for q in questions:
        if mode == "hybrid":
            ids = [item_id for item_id, _ in rrf([q["dense"], q["lexical"]])]
        else:
            ids = q["dense"]
        ranks.append(first_relevant_rank(ids, q["relevant"]))
    misses = [q["id"] for q, rank in zip(questions, ranks) if rank is None or rank > k]
    return {"n": len(questions), "recall": recall_at_k(ranks, k), "mrr": mrr(ranks), "misses": misses}
