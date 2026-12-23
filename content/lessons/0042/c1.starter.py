# Lesson 42, challenge 1: adapt Knowledge Base results, then explain a miss.
# Replace each NotImplementedError with your code. Keep the signatures.
from pathlib import PurePosixPath


def normalise(text: str) -> str:
    """Collapse every run of whitespace to a single space (lesson 13)."""
    return " ".join(text.split())


def to_result(rank: int, item: dict) -> dict:
    """One retrievalResults entry as a dict with doc_id, chunk_id, source, text and score."""
    raise NotImplementedError("read the uri with chained .get(), take its stem, build the dict")


def classify(results: list[dict], doc_id: str, evidence: str) -> str:
    """'found', 'in pieces' or 'not retrieved' for one golden item."""
    raise NotImplementedError("keep the right document's texts, test the whole quote, then each word")
