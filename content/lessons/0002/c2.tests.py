import json

from challenge import same_dimensions, summarise


def records_json(vectors, first_id=0):
    return json.dumps(
        [{"id": first_id + i, "text": f"sentence {i}", "vector": v} for i, v in enumerate(vectors)]
    )


def error_from(text):
    try:
        got = summarise(text)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"expected a ValueError, but summarise returned {got!r}")


def test_same_dimensions_true():
    """Vectors that all have the same length give True."""
    got = same_dimensions([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
    assert got is True, f"expected True, got {got!r}"


def test_same_dimensions_false():
    """One shorter vector gives False."""
    got = same_dimensions([[1.0, 2.0], [3.0], [5.0, 6.0]])
    assert got is False, f"expected False, got {got!r}"


def test_same_dimensions_empty():
    """An empty list gives True, without an IndexError."""
    got = same_dimensions([])
    assert got is True, f"expected True for [], got {got!r}"


def test_summarise_counts_records_and_dimensions():
    """A good file gives (number of records, dimensions)."""
    got = summarise(records_json([[1.0, 0.0, 0.0], [0.9, 0.1, 0.0], [0.0, 1.0, 0.0], [0.1, 0.9, 0.2], [0.0, 0.2, 1.0]]))
    assert got == (5, 3), f"expected (5, 3), got {got!r}"


def test_summarise_real_size():
    """Ten records of 256 floats give (10, 256), like the real model's file."""
    got = summarise(records_json([[0.5] * 256 for _ in range(10)]))
    assert got == (10, 256), f"expected (10, 256), got {got!r}"


def test_empty_file_is_an_error():
    """An empty array raises ValueError('no records in file')."""
    got = error_from("[]")
    assert got == "no records in file", f"expected the message 'no records in file', got {got!r}"


def test_ragged_file_names_the_record():
    """A short vector raises ValueError naming that record's id and both lengths."""
    got = error_from(records_json([[1.0, 0.0, 0.0], [0.9, 0.1, 0.0], [0.0, 1.0, 0.0], [0.1, 0.9, 0.2], [0.0, 0.2]]))
    want = "record 4 has 2 dimensions, expected 3"
    assert got == want, f"expected the message {want!r}, got {got!r}"


def test_reports_the_first_bad_record_by_its_id():
    """With two bad records the first is reported, using its id field and not its position."""
    got = error_from(records_json([[1.0, 2.0], [1.0, 2.0, 3.0], [1.0]], first_id=10))
    want = "record 11 has 3 dimensions, expected 2"
    assert got == want, f"expected the message {want!r}, got {got!r}"
