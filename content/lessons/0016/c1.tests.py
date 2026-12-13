from challenge import Claim, Faithfulness, extract_json, parse_faithfulness


def raises_value_error(fn, *args):
    """Returns the ValueError that fn(*args) raised, or None if it returned normally."""
    try:
        fn(*args)
    except ValueError as error:
        return error
    return None


def test_extract_json_strips_a_code_fence():
    """extract_json removes the prose and the code fence around the object."""
    got = extract_json('Here you go:\n```json\n{"relevant": true, "reason": "ok"}\n```')
    want = '{"relevant": true, "reason": "ok"}'
    assert got == want, f"expected {want!r}, got {got!r}"


def test_extract_json_keeps_the_outermost_braces():
    """With nested objects, the slice runs from the first { to the last }."""
    text = 'Sure! {"claims": [{"claim": "a", "supported": true}]} Hope that helps.'
    got = extract_json(text)
    want = '{"claims": [{"claim": "a", "supported": true}]}'
    assert got == want, f"expected {want!r}, got {got!r} (use find for the first brace and rfind for the last)"
    bare = extract_json('{"a": 1}')
    assert bare == '{"a": 1}', f"a reply that is already pure JSON comes back unchanged, got {bare!r}"


def test_extract_json_raises_when_there_is_no_object():
    """No braces, or a } before the only {, raises ValueError that quotes the start of the text."""
    error = raises_value_error(extract_json, "I am sorry, I cannot judge this answer.")
    assert error is not None, "a reply with no braces must raise ValueError, but the call returned normally"
    assert "I am sorry" in str(error), f"the message should include the start of the text so you can debug the judge; it was {str(error)!r}"
    for text in ["} then {", "only an opening {", "only a closing }"]:
        assert raises_value_error(extract_json, text) is not None, f"{text!r} holds no {{...}} pair and must raise ValueError"


def test_score_is_supported_over_total():
    """Three supported claims out of four is 0.75."""
    verdict = Faithfulness(claims=[Claim("a", True), Claim("b", True), Claim("c", False), Claim("d", True)])
    got = verdict.score
    assert not callable(got), "score should be a property: verdict.score, not verdict.score()"
    assert abs(got - 0.75) < 1e-9, f"expected 0.75, got {got!r}"


def test_score_with_no_claims_is_zero():
    """An empty claim list scores 0.0 and does not divide by zero."""
    try:
        got = Faithfulness(claims=[]).score
    except ZeroDivisionError:
        raise AssertionError("an empty claim list divided by zero; return 0.0 for it")
    assert got == 0.0, f"expected 0.0, got {got!r}"


def test_parse_a_wrapped_reply():
    """parse_faithfulness reads a fenced reply into Claim objects and scores it."""
    reply = 'Here you go:\n```json\n{"claims": [{"claim": "a", "supported": true}, {"claim": "b", "supported": false}]}\n```'
    verdict = parse_faithfulness(reply)
    assert isinstance(verdict, Faithfulness), f"expected a Faithfulness, got {type(verdict).__name__}"
    assert verdict.claims == [Claim("a", True), Claim("b", False)], f"unexpected claims: {verdict.claims!r}"
    assert abs(verdict.score - 0.5) < 1e-9, f"one of two claims is supported: expected 0.5, got {verdict.score!r}"


def test_parse_ignores_extra_keys():
    """Keys the shape does not mention are ignored."""
    reply = '{"claims": [{"claim": "a", "supported": true, "why": "stated in source 2"}], "note": "done"}'
    verdict = parse_faithfulness(reply)
    assert verdict.claims == [Claim("a", True)], f"expected one supported claim, got {verdict.claims!r}"


def test_parse_rejects_broken_json():
    """Braces around something that is not JSON raise ValueError."""
    for reply in ["not json at all", "{claims: yes}", '{"claims": [{"claim": "a", "supported": true}'  + ", oops}"]:
        assert raises_value_error(parse_faithfulness, reply) is not None, f"{reply!r} is not valid JSON and must raise ValueError"


def test_parse_rejects_the_wrong_shape():
    """Valid JSON of the wrong shape raises ValueError; no verdict is guessed."""
    bad = [
        '{"relevant": true, "reason": "ok"}',
        '{"claims": "none"}',
        '{"claims": ["a is supported"]}',
        '{"claims": [{"claim": "a"}]}',
        '{"claims": [{"claim": "a", "supported": "mostly"}]}',
        '{"claims": [{"claim": "a", "supported": 1}]}',
        '{"claims": [{"claim": 7, "supported": true}]}',
    ]
    for reply in bad:
        assert raises_value_error(parse_faithfulness, reply) is not None, (
            f"{reply!r} does not fit the shape and must raise ValueError, but a verdict came back"
        )
