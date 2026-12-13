def parse_sentences(text: str) -> list[str]:
    """One stripped item per line of `text`, skipping blank lines."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def fake_embed(texts: list[str]) -> list[list[float]]:
    """A stand-in model: [length, number of spaces, 1.0] for each text."""
    return [[float(len(text)), float(text.count(" ")), 1.0] for text in texts]


def build_records(texts: list[str], vectors: list[list[float]]) -> list[dict]:
    """Pair each text with its vector: {"id": i, "text": text, "vector": vector}."""
    return [
        {"id": i, "text": text, "vector": vector}
        for i, (text, vector) in enumerate(zip(texts, vectors))
    ]
