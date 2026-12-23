from pathlib import PurePosixPath


def normalise(text: str) -> str:
    """Collapse every run of whitespace to a single space (lesson 13)."""
    return " ".join(text.split())


def to_result(rank: int, item: dict) -> dict:
    """One retrievalResults entry as a dict with doc_id, chunk_id, source, text and score."""
    uri = item.get("location", {}).get("s3Location", {}).get("uri", "")
    doc_id = PurePosixPath(uri).stem
    return {
        "doc_id": doc_id,
        "chunk_id": f"{doc_id}#kb{rank}",
        "source": uri,
        "text": item["content"].get("text", ""),
        "score": item.get("score", 0.0),
    }


def classify(results: list[dict], doc_id: str, evidence: str) -> str:
    """'found', 'in pieces' or 'not retrieved' for one golden item."""
    texts = [normalise(r["text"]) for r in results if r["doc_id"] == doc_id]
    quote = normalise(evidence)
    if any(quote in text for text in texts):
        return "found"
    if all(any(word in text for text in texts) for word in quote.split()):
        return "in pieces"
    return "not retrieved"
