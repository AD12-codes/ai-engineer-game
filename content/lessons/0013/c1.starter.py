# Lesson 13, challenge 1: find the evidence.
# Replace each NotImplementedError with your code. Keep the signatures.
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
    """Collapse every run of whitespace into a single space."""
    raise NotImplementedError("split on whitespace, then join with one space")


def is_relevant(chunk: Chunk, item: GoldenItem) -> bool:
    """Same document, and the evidence quote is inside the chunk text."""
    raise NotImplementedError("compare doc_id, then look for the normalised evidence")


def first_relevant_rank(results: list[Chunk], item: GoldenItem) -> int | None:
    """1-based position of the first relevant result, or None."""
    raise NotImplementedError("walk the results with their rank, starting at 1")
