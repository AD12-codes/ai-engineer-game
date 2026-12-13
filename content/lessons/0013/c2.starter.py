# Lesson 13, challenge 2: recall@k, MRR and the evaluation report.
# Replace each NotImplementedError with your code. Keep the signatures.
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
    raise NotImplementedError("count the ranks that are not None and <= k, divide by all of them")


def mrr(ranks: list[int | None]) -> float:
    """Mean of 1 / rank; a missing rank contributes 0."""
    raise NotImplementedError("sum 1 / rank over the hits, divide by the number of questions")


def evaluate(items: list[GoldenItem], search: Callable[[str], list[Chunk]], k: int = 5) -> dict:
    """Run every answerable item through search and report n, recall@k, mrr and misses."""
    raise NotImplementedError("filter to answerable, collect ranks, build the report dict")
