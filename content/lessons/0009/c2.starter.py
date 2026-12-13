# Lesson 9, challenge 2: pass two of the chunker, and Chunks with ids.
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
    raise NotImplementedError("check overlap, split to max_chars - overlap, then merge with a `current` string")


def chunk_document(doc: Document, max_chars: int = 2000, overlap: int = 200) -> list[Chunk]:
    """One Chunk per piece of doc.text, with ids doc_id#0, doc_id#1, ..."""
    raise NotImplementedError("enumerate(chunk_text(...)) and build a Chunk for each")
