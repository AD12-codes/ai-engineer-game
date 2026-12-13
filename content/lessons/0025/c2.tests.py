from challenge import final_answer_errors, parse_final_answer

GOOD = {"answer": "3 tickets are open.", "sources": ["tickets table"], "confidence": "high"}
BAD_CONFIDENCE = "confidence: must be 'high', 'medium' or 'low'"


def test_valid_answer_has_no_errors():
    """A complete, correct dict gives an empty error list and parses to the same three fields."""
    errors = final_answer_errors(dict(GOOD))
    assert errors == [], f"a valid answer has no errors, got {errors!r}"
    got = parse_final_answer(dict(GOOD))
    assert got == GOOD, f"expected {GOOD!r}, got {got!r}"


def test_sources_default_to_an_empty_list():
    """Leaving out sources is fine, and the parsed result has sources == []."""
    got = parse_final_answer({"answer": "Done.", "confidence": "low"})
    assert got == {"answer": "Done.", "sources": [], "confidence": "low"}, \
        f"missing sources should become [], got {got!r}"


def test_missing_fields_are_named():
    """An empty dict reports that answer and confidence are required, in that order."""
    got = final_answer_errors({})
    want = ["answer: field required", "confidence: field required"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_confidence_must_be_one_of_three():
    """A confidence outside high, medium, low is an error, and the match is exact."""
    for bad in ["certain", "High", "", None, 3]:
        got = final_answer_errors({"answer": "Done.", "confidence": bad})
        assert got == [BAD_CONFIDENCE], f"confidence {bad!r} should give [{BAD_CONFIDENCE!r}], got {got!r}"
    for good in ["high", "medium", "low"]:
        got = final_answer_errors({"answer": "Done.", "confidence": good})
        assert got == [], f"confidence {good!r} is valid, got {got!r}"


def test_wrong_types_are_reported():
    """A non-string answer and a sources value that is not a list of strings are errors."""
    got = final_answer_errors({"answer": 42, "confidence": "high"})
    assert got == ["answer: must be a string"], f"answer 42 should give ['answer: must be a string'], got {got!r}"
    for bad in ["shop.db", ["a", 2], None, ("a", "b"), {"a": 1}]:
        got = final_answer_errors({"answer": "Done.", "sources": bad, "confidence": "high"})
        assert got == ["sources: must be a list of strings"], \
            f"sources {bad!r} should give ['sources: must be a list of strings'], got {got!r}"


def test_every_error_is_collected_in_order():
    """All problems come back together, ordered answer, sources, confidence."""
    got = final_answer_errors({"answer": None, "sources": "x", "confidence": "certain"})
    want = ["answer: must be a string", "sources: must be a list of strings", BAD_CONFIDENCE]
    assert got == want, f"expected all three errors in order {want!r}, got {got!r}"


def test_parse_raises_with_all_errors_joined():
    """parse_final_answer raises ValueError with the errors joined by '; '."""
    try:
        got = parse_final_answer({"answer": 42, "confidence": "certain"})
    except ValueError as exc:
        want = "answer: must be a string; " + BAD_CONFIDENCE
        assert str(exc) == want, f"expected the message {want!r}, got {str(exc)!r}"
    else:
        raise AssertionError(f"expected ValueError for an invalid answer, but got {got!r} back")


def test_extra_keys_are_dropped():
    """Keys outside the shape are ignored and do not appear in the result."""
    got = parse_final_answer({"answer": "Done.", "confidence": "medium", "mood": "cheerful"})
    assert sorted(got) == ["answer", "confidence", "sources"], \
        f"the result has exactly answer, sources and confidence, got keys {sorted(got)!r}"


def test_result_does_not_share_lists():
    """Each result owns its sources list: no shared default and no alias of the caller's list."""
    first = parse_final_answer({"answer": "a", "confidence": "high"})
    second = parse_final_answer({"answer": "b", "confidence": "high"})
    first["sources"].append("leak")
    assert second["sources"] == [], f"two results share one default list: second has {second['sources']!r}"
    mine = ["tickets table"]
    got = parse_final_answer({"answer": "a", "sources": mine, "confidence": "high"})
    assert got["sources"] == mine and got["sources"] is not mine, \
        "sources should be a copy of the caller's list, not the same object"
