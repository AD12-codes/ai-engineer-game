from challenge import Document, ValidationError, create_document, validate_document

GOOD = {
    "doc_id": "kyc-2016",
    "title": "Master Direction - Know Your Customer",
    "source": "https://example.com/kyc",
    "date": "2016-02-25",
    "text": "Banks must verify identity.",
}


def errors_for(data):
    try:
        got = validate_document(data)
    except ValidationError as exc:
        return exc.errors
    raise AssertionError(f"expected ValidationError for {data!r}, but got {got!r}")


def test_valid_document_comes_back_typed():
    """A complete, well-typed dict becomes a Document with the same values."""
    got = validate_document(GOOD)
    assert isinstance(got, Document), f"expected a Document, got {type(got).__name__}"
    assert got == Document(**GOOD), f"fields do not match the input: {got!r}"


def test_date_may_be_left_out():
    """date is optional: leaving it out gives date=None."""
    data = {k: v for k, v in GOOD.items() if k != "date"}
    got = validate_document(data)
    assert got.date is None, f"expected date None when the key is missing, got {got.date!r}"


def test_date_may_be_null():
    """date is nullable: an explicit None is accepted."""
    got = validate_document({**GOOD, "date": None})
    assert got.date is None, f"expected date None, got {got.date!r}"


def test_missing_required_field_is_named():
    """A missing required field gives (field, "Field required")."""
    data = {k: v for k, v in GOOD.items() if k != "title"}
    got = errors_for(data)
    assert got == [("title", "Field required")], f"expected [('title', 'Field required')], got {got!r}"


def test_a_number_is_not_turned_into_a_string():
    """doc_id=2016 is rejected, not converted to "2016"."""
    got = errors_for({**GOOD, "doc_id": 2016})
    assert got == [("doc_id", "Input should be a valid string")], f"expected one error on doc_id, got {got!r}"


def test_null_is_not_allowed_for_a_required_string():
    """None is fine for date but not for text."""
    got = errors_for({**GOOD, "text": None})
    assert got == [("text", "Input should be a valid string")], f"text=None should be rejected, got {got!r}"


def test_date_of_the_wrong_type_is_rejected():
    """date may be a string or None, but not a number."""
    got = errors_for({**GOOD, "date": 20160225})
    assert got == [("date", "Input should be a valid string")], f"date=20160225 should be rejected, got {got!r}"


def test_every_error_is_collected_in_field_order():
    """All problems are reported at once, in the order doc_id, title, source, date, text."""
    got = errors_for({"doc_id": 7, "source": "https://example.com", "date": False})
    want = [
        ("doc_id", "Input should be a valid string"),
        ("title", "Field required"),
        ("date", "Input should be a valid string"),
        ("text", "Field required"),
    ]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_unknown_keys_are_ignored():
    """An extra key in the input is dropped without an error."""
    got = validate_document({**GOOD, "author": "RBI"})
    assert got == Document(**GOOD), f"the extra key should be ignored, got {got!r}"


def test_route_returns_200_and_a_plain_dict():
    """create_document answers (200, dict) for a valid body."""
    status, body = create_document(GOOD)
    assert status == 200, f"expected status 200, got {status}"
    assert body == GOOD, f"expected the document as a plain dict, got {body!r}"
    assert type(body) is dict, f"the body must be a dict (use asdict), got {type(body).__name__}"


def test_route_returns_422_naming_the_bad_fields():
    """create_document answers 422 with one detail entry per error."""
    got = create_document({"doc_id": 2016, "title": "KYC", "source": "https://example.com/kyc"})
    want = (422, {"detail": [
        {"loc": ["body", "doc_id"], "msg": "Input should be a valid string"},
        {"loc": ["body", "text"], "msg": "Field required"},
    ]})
    assert got == want, f"expected {want!r}, got {got!r}"
