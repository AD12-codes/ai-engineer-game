# Lesson 10, challenge 1: the Qdrant calls of store.py, on an in-memory collection.
import math
import uuid
from dataclasses import asdict, dataclass


@dataclass(kw_only=True)
class Chunk:
    chunk_id: str  # f"{doc_id}#{n}"
    doc_id: str
    title: str
    source: str
    text: str


@dataclass(kw_only=True)
class SearchResult(Chunk):
    score: float


@dataclass
class Point:
    id: str
    vector: list[float]
    payload: dict


@dataclass
class Hit:
    payload: dict
    score: float


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


class Collection:
    """A stand-in for one Qdrant collection with cosine distance."""

    def __init__(self, dim: int) -> None:
        self.dim = dim
        self.points: dict[str, Point] = {}

    def count(self) -> int:
        return len(self.points)

    def upsert(self, points: list[Point]) -> None:
        """Insert or overwrite by id. Reject vectors of the wrong size."""
        raise NotImplementedError("check len(point.vector) against self.dim, then self.points[point.id] = point")

    def query(self, vector: list[float], limit: int) -> list[Hit]:
        """The `limit` most similar points, best first."""
        raise NotImplementedError("score every point with cosine, sort descending, slice")


def point_id(chunk_id: str) -> str:
    """A deterministic UUID for a chunk id such as 'kyc-2016#3'."""
    raise NotImplementedError("uuid.uuid5 with uuid.NAMESPACE_URL, as a str")


def upsert_chunks(collection: Collection, chunks: list[Chunk], vectors: list[list[float]]) -> None:
    """Store each chunk as a point: deterministic id, its vector, the chunk as payload."""
    raise NotImplementedError("zip(chunks, vectors, strict=True) and build a Point for each pair")


def search(collection: Collection, vector: list[float], k: int) -> list[SearchResult]:
    """The k nearest chunks, each with its score."""
    raise NotImplementedError("one SearchResult per hit: **hit.payload plus score")
