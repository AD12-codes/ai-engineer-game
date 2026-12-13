# Lesson 7, challenge 2: what pydantic and FastAPI do with a request body.
from dataclasses import asdict, dataclass


@dataclass(kw_only=True)
class Document:
    """The cleaned form of one source document."""

    doc_id: str
    title: str
    source: str
    date: str | None = None
    text: str


class ValidationError(Exception):
    """Raised with every problem found: a list of (field, message) tuples."""

    def __init__(self, errors: list[tuple[str, str]]) -> None:
        super().__init__(f"{len(errors)} validation error(s) for Document")
        self.errors = errors


MISSING = "Field required"
NOT_A_STRING = "Input should be a valid string"


def validate_document(data: dict) -> Document:
    """Return a Document, or raise ValidationError listing every bad field."""
    raise NotImplementedError("check each field, collect (field, message) tuples, raise if any")


def create_document(body: dict) -> tuple[int, dict]:
    """The POST route: (200, document as dict) or (422, {"detail": [...]})."""
    raise NotImplementedError("call validate_document inside try / except ValidationError")
