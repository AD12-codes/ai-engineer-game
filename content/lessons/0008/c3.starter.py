# Lesson 8, challenge 3: one bad file must not stop the run.
import json
import re
from dataclasses import dataclass
from pathlib import Path

MIN_CHARS = 40  # the lesson uses 200; smaller here so the test data stays readable


@dataclass(kw_only=True)
class Document:
    doc_id: str
    title: str
    source: str
    date: str | None = None
    text: str


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def extract(name: str, files: dict[str, str]) -> str:
    """Stand-in for extract_pdf / extract_html: the raw text of one file."""
    if Path(name).suffix.lower() not in {".pdf", ".html", ".htm"}:
        raise ValueError(f"unsupported file type: {name}")
    if name not in files:
        raise FileNotFoundError(f"No such file: {name}")
    return files[name]


def load_manifest(text: str) -> dict[str, dict]:
    """Parse manifest.jsonl content into {file name: row}."""
    raise NotImplementedError("one json.loads per non-blank line, keyed by row['file']")


def to_document(name: str, meta: dict, files: dict[str, str]) -> Document:
    """Build the Document for one file. Let any exception escape."""
    raise NotImplementedError("slugify the stem, meta[...] for required keys, meta.get for date")


def ingest(manifest_text: str, files: dict[str, str]) -> tuple[list[Document], list[str]]:
    """Return (documents, skip messages). Never raises for one bad file."""
    raise NotImplementedError("loop over the manifest with try / except Exception and continue")
