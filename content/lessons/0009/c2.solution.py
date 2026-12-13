from dataclasses import dataclass

SEPARATORS = ["\n\n", "\n", ". ", " "]


@dataclass(kw_only=True)
class Document:
    doc_id: str
    title: str
    source: str
    date: str | None = None
    text: str


@dataclass(kw_only=True)
class Chunk:
    chunk_id: str  # f"{doc_id}#{n}"
    doc_id: str
    title: str
    source: str
    text: str


def split_recursive(text: str, max_chars: int, separators: list[str]) -> list[str]:
    """Split text into pieces of at most max_chars, preferring the earliest separator."""
    if len(text) <= max_chars:
        return [text]
    if not separators:
        return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]
    sep, rest = separators[0], separators[1:]
    parts = text.split(sep)
    # Put the separator back on every part but the last, so no character is lost.
    parts = [p + sep for p in parts[:-1]] + [parts[-1]]
    pieces: list[str] = []
    for part in parts:
        if not part:
            continue
        if len(part) <= max_chars:
            pieces.append(part)
        else:
            pieces.extend(split_recursive(part, max_chars, rest))
    return pieces


def chunk_text(text: str, max_chars: int = 2000, overlap: int = 200) -> list[str]:
    """Greedy-merge pieces into chunks of at most max_chars; each chunk after the
    first starts with the last `overlap` characters of the chunk before it."""
    if overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    pieces = split_recursive(text, max_chars - overlap, SEPARATORS)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) > max_chars:
            chunks.append(current)
            current = current[len(current) - overlap :] if overlap else ""
        current += piece
    if current.strip():
        chunks.append(current)
    return chunks


def chunk_document(doc: Document, max_chars: int = 2000, overlap: int = 200) -> list[Chunk]:
    """One Chunk per piece of doc.text, with ids doc_id#0, doc_id#1, ..."""
    return [
        Chunk(chunk_id=f"{doc.doc_id}#{n}", doc_id=doc.doc_id, title=doc.title, source=doc.source, text=text)
        for n, text in enumerate(chunk_text(doc.text, max_chars, overlap))
    ]
