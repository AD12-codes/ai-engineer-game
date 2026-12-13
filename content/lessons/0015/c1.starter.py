# Lesson 15, challenge 1: rerank the top candidates.
# Replace the NotImplementedError with your code. Keep the signature.
from collections.abc import Callable
from dataclasses import dataclass, replace


@dataclass
class SearchResult:
    chunk_id: str
    doc_id: str
    title: str
    source: str
    text: str
    score: float


# rerank(query, documents) -> one score per document, in the same order as the input.
Rerank = Callable[[str, list[str]], list[float]]


def rerank_results(
    query: str,
    results: list[SearchResult],
    rerank: Rerank,
    candidates: int = 20,
    k: int = 5,
) -> list[SearchResult]:
    """Re-order the first `candidates` results by reranker score and return the top k."""
    raise NotImplementedError("take the pool, score its texts in one call, sort by score, copy the top k")
