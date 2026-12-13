# Lesson 10, challenge 2: a fake embedder, and a pipeline that takes its embedder as a value.
import hashlib
import math
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass

DIM = 384

EmbedFn = Callable[[list[str]], list[list[float]]]


class Store:
    """A minimal vector store. Vectors are expected to have length 1, so dot product is cosine."""

    def __init__(self) -> None:
        self.rows: dict[str, list[float]] = {}

    def upsert(self, ids: list[str], vectors: list[list[float]]) -> None:
        for chunk_id, vector in zip(ids, vectors, strict=True):
            self.rows[chunk_id] = vector

    def search(self, vector: list[float], k: int) -> list[tuple[str, float]]:
        scored = [(chunk_id, sum(x * y for x, y in zip(vector, row))) for chunk_id, row in self.rows.items()]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:k]


def real_embed(texts: list[str]) -> list[list[float]]:
    """Stands for embedder.embed, which loads BAAI/bge-small-en-v1.5. Not available here."""
    raise RuntimeError("the real model is not available in tests: pass embed=fake_embed")


def _bucket(token: str) -> int:
    """A stable bucket in range(DIM) for a token, from SHA-256."""
    raise NotImplementedError("hashlib.sha256 of the encoded token, first 4 bytes as an int, modulo DIM")


def fake_embed(texts: list[str]) -> list[list[float]]:
    """Bag-of-words hashing: same words give nearby vectors. No model, no network."""
    raise NotImplementedError("count tokens into buckets, then divide by the length (or by 1.0 if it is zero)")


def batched(items: list, size: int) -> Iterator[list]:
    """Yield items in slices of `size`."""
    raise NotImplementedError("a for loop over range(0, len(items), size) with yield")


@dataclass
class Pipeline:
    store: Store
    embed: EmbedFn = real_embed

    def index(self, chunks: list[dict], batch_size: int = 64) -> None:
        """Embed the chunks batch by batch and store the vectors under their chunk ids."""
        raise NotImplementedError("for each batch: one self.embed call, one self.store.upsert call")

    def search(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        """Embed the query and return the k best (chunk_id, score) pairs."""
        raise NotImplementedError("self.embed takes a list and returns a list: wrap the query, unwrap the vector")
