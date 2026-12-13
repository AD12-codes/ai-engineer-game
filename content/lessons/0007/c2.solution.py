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
    errors: list[tuple[str, str]] = []
    for name in ["doc_id", "title", "source", "date", "text"]:
        optional = name == "date"
        if name not in data:
            if not optional:
                errors.append((name, MISSING))
            continue
        value = data[name]
        if isinstance(value, str) or (optional and value is None):
            continue
        errors.append((name, NOT_A_STRING))
    if errors:
        raise ValidationError(errors)
    return Document(
        doc_id=data["doc_id"],
        title=data["title"],
        source=data["source"],
        date=data.get("date"),
        text=data["text"],
    )


def create_document(body: dict) -> tuple[int, dict]:
    """The POST route: (200, document as dict) or (422, {"detail": [...]})."""
    try:
        doc = validate_document(body)
    except ValidationError as exc:
        detail = [{"loc": ["body", name], "msg": message} for name, message in exc.errors]
        return 422, {"detail": detail}
    return 200, asdict(doc)
