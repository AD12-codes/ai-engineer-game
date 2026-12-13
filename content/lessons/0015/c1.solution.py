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
    pool = results[:candidates]
    scores = rerank(query, [result.text for result in pool])
    ranked = sorted(zip(scores, pool), key=lambda pair: -pair[0])
    return [replace(result, score=score) for score, result in ranked[:k]]
