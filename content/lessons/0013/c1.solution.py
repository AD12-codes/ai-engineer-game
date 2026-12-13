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
    return " ".join(text.split())


def is_relevant(chunk: Chunk, item: GoldenItem) -> bool:
    """Same document, and the evidence quote is inside the chunk text."""
    return chunk.doc_id == item.doc_id and normalise(item.evidence) in normalise(chunk.text)


def first_relevant_rank(results: list[Chunk], item: GoldenItem) -> int | None:
    """1-based position of the first relevant result, or None."""
    for rank, chunk in enumerate(results, start=1):
        if is_relevant(chunk, item):
            return rank
    return None
