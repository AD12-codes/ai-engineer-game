from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    source: str
    text: str


@dataclass
class GoldenItem:
    id: str
    question: str
    doc_id: str
    evidence: str
    answerable: bool = True


def normalise(text: str) -> str:
    return " ".join(text.split())


def is_relevant(chunk: Chunk, item: GoldenItem) -> bool:
    return chunk.doc_id == item.doc_id and normalise(item.evidence) in normalise(chunk.text)


def first_relevant_rank(results: list[Chunk], item: GoldenItem) -> int | None:
    """1-based position of the first relevant result, or None. (Challenge 1.)"""
    for rank, chunk in enumerate(results, start=1):
        if is_relevant(chunk, item):
            return rank
    return None


def recall_at_k(ranks: list[int | None], k: int) -> float:
    """Share of questions whose first relevant result is at rank k or better."""
    return sum(1 for rank in ranks if rank is not None and rank <= k) / len(ranks)


def mrr(ranks: list[int | None]) -> float:
    """Mean of 1 / rank; a missing rank contributes 0."""
    return sum(1 / rank for rank in ranks if rank is not None) / len(ranks)


def evaluate(items: list[GoldenItem], search: Callable[[str], list[Chunk]], k: int = 5) -> dict:
    """Run every answerable item through search and report n, recall@k, mrr and misses."""
    answerable = [item for item in items if item.answerable]
    ranks = [first_relevant_rank(search(item.question), item) for item in answerable]
    misses = [item.id for item, rank in zip(answerable, ranks) if rank is None or rank > k]
    return {"n": len(answerable), f"recall@{k}": recall_at_k(ranks, k), "mrr": mrr(ranks), "misses": misses}
