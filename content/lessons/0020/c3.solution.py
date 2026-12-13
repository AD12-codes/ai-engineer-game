from collections.abc import Callable

Post = Callable[[str, dict], tuple[int, dict]]

BATCH = 64  # texts per HTTP request: keeps each body far below axum's 2 MB limit


class HTTPStatusError(Exception):
    """Stands in for httpx.HTTPStatusError: the service answered, but not with a 2xx status."""


def _raise_for_status(url: str, status: int) -> None:
    if not 200 <= status < 300:
        raise HTTPStatusError(f"{url} answered {status}")


def _embed_remote(base_url: str, texts: list[str], post: Post) -> list[list[float]]:
    """Vectors from the Rust service, BATCH texts per request, in the order given."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH):
        url = f"{base_url}/embed"
        status, body = post(url, {"texts": texts[start : start + BATCH]})
        _raise_for_status(url, status)  # a 4xx or 5xx becomes an exception, not a wrong answer
        vectors.extend(body["vectors"])
    return vectors


def _rerank_remote(base_url: str, query: str, documents: list[str], post: Post) -> list[float]:
    """Scores from the Rust service, one per document, in the order given."""
    url = f"{base_url}/rerank"
    status, body = post(url, {"query": query, "documents": documents})
    _raise_for_status(url, status)
    scores = body["scores"]
    if len(scores) != len(documents):
        raise ValueError(f"asked about {len(documents)} documents, got {len(scores)} scores")
    return scores


def embed(texts: list[str], env: dict, post: Post, local: Callable[[list[str]], list[list[float]]]) -> list[list[float]]:
    """Embed through the Rust service when env has EMBED_URL, otherwise with the local model."""
    if not texts:
        return []
    base_url = env.get("EMBED_URL")
    if base_url:
        return _embed_remote(base_url, texts, post)
    return local(texts)
