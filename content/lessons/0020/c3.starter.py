# Lesson 20, challenge 3: switch Python over to the Rust service.
# Replace each NotImplementedError with your code. Keep the signatures.
#
# The real code uses httpx. Here the HTTP call is a function you are handed:
#     post(url, payload) -> (status_code, body)
# so the tests can play the Rust service without a network.
from collections.abc import Callable

Post = Callable[[str, dict], tuple[int, dict]]

BATCH = 64  # texts per HTTP request: keeps each body far below axum's 2 MB limit


class HTTPStatusError(Exception):
    """Stands in for httpx.HTTPStatusError: the service answered, but not with a 2xx status."""


def _embed_remote(base_url: str, texts: list[str], post: Post) -> list[list[float]]:
    """Vectors from the Rust service, BATCH texts per request, in the order given."""
    raise NotImplementedError("POST each slice of BATCH texts to /embed, raise on a non-2xx status, collect the vectors")


def _rerank_remote(base_url: str, query: str, documents: list[str], post: Post) -> list[float]:
    """Scores from the Rust service, one per document, in the order given."""
    raise NotImplementedError("POST to /rerank, raise on a non-2xx status, check the number of scores")


def embed(texts: list[str], env: dict, post: Post, local: Callable[[list[str]], list[list[float]]]) -> list[list[float]]:
    """Embed through the Rust service when env has EMBED_URL, otherwise with the local model."""
    raise NotImplementedError("empty input first, then choose remote or local; no fall-back")
