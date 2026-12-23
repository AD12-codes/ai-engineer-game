# Lesson 10, challenge 1: an in-memory vector index with the rules of S3 Vectors.
# Replace each NotImplementedError with your code. Keep the signatures.
import math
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
class Record:
    key: str
    vector: list[float]
    metadata: dict


@dataclass
class Hit:
    key: str
    distance: float
    metadata: dict


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


class VectorIndex:
    """A stand-in for one S3 Vectors index with the cosine distance metric."""

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.records: dict[str, Record] = {}

    def count(self) -> int:
        return len(self.records)

    def put(self, records: list[Record]) -> None:
        """Insert or overwrite by key. Reject vectors of the wrong size."""
        raise NotImplementedError("check len(record.vector) against self.dimension, then self.records[record.key] = record")

    def query(self, vector: list[float], top_k: int) -> list[Hit]:
        """The `top_k` nearest records, smallest distance first."""
        raise NotImplementedError("build a Hit with distance 1.0 - cosine for every record, sort ascending by distance, slice")


def upsert_chunks(index: VectorIndex, chunks: list[Chunk], vectors: list[list[float]]) -> None:
    """Store each chunk as a record: its chunk id as the key, its vector, the chunk as metadata."""
    raise NotImplementedError("zip(chunks, vectors, strict=True) and build a Record for each pair, then index.put")


def search(index: VectorIndex, vector: list[float], k: int) -> list[SearchResult]:
    """The k nearest chunks, each with a score where higher is better."""
    raise NotImplementedError("one SearchResult per hit: **hit.metadata plus score = 1.0 - hit.distance")
