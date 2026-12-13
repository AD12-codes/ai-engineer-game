import json

from challenge import read_stream


def event(delta, finish=None):
    body = {
        "choices": [{"delta": delta, "finish_reason": finish, "index": 0}],
        "created": 1795719114,
        "id": "chatcmpl-2",
        "model": "fake-ticket-triage",
        "object": "chat.completion.chunk",
    }
    return "data: " + json.dumps(body, separators=(",", ":")) + "\n\n"


ROLE = event({"content": "", "role": "assistant"})
DONE = "data: [DONE]\n\n"


def test_joins_the_pieces():
    """The content of every delta is glued together in order."""
    body = ROLE + event({"content": "Hel"}) + event({"content": "lo"}) + event({}, "stop") + DONE
    got = read_stream(body)
    assert got["text"] == "Hello", f"expected text 'Hello', got {got['text']!r}"


def test_reports_finish_reason_and_done():
    """finish_reason comes from the last JSON chunk and done is True once [DONE] was seen."""
    body = ROLE + event({"content": "Hi"}) + event({}, "length") + DONE
    got = read_stream(body)
    assert got["finish_reason"] == "length", f"expected finish_reason 'length', got {got['finish_reason']!r}"
    assert got["done"] is True, f"the stream ended with [DONE], so done should be True, got {got['done']!r}"


def test_counts_only_pieces_with_text():
    """The role chunk (empty content) and the finish chunk (no content) are not counted as pieces."""
    body = ROLE + event({"content": "a"}) + event({"content": "b"}) + event({"content": "c"}) + event({}, "stop") + DONE
    got = read_stream(body)
    assert got["pieces"] == 3, f"three deltas carried text, got pieces={got['pieces']!r}"


def test_the_lessons_stream_is_valid_json_again():
    """The lesson's stream, read back, is the model's JSON answer with its quotes intact."""
    parts = ['{"intent": ', '"billing", ', '"priority": ', '"high", ', '"product": ', 'null, ', '"summary": ', '"refund ', 'please"}']
    body = ROLE + "".join(event({"content": p}) for p in parts) + event({}, "stop") + DONE
    got = read_stream(body)
    ticket = json.loads(got["text"])
    assert ticket["summary"] == "refund please", f"the joined text should parse as the ticket JSON, got {got['text']!r}"
    assert got["pieces"] == 9, f"expected 9 pieces, got {got['pieces']!r}"


def test_escaped_newline_stays_inside_one_piece():
    """A newline inside a piece arrives escaped, so it does not split the event and comes back as a real newline."""
    body = ROLE + event({"content": "line one\nline two"}) + event({}, "stop") + DONE
    got = read_stream(body)
    assert got["text"] == "line one\nline two", f"got {got['text']!r}"
    assert got["pieces"] == 1, f"expected one piece, got {got['pieces']!r}"


def test_ignores_what_is_not_a_data_event():
    """Comment events such as ': keep-alive' and empty parts are skipped."""
    body = ": keep-alive\n\n" + ROLE + event({"content": "ok"}) + "\n\n" + ": ping\n\n" + event({}, "stop") + DONE
    got = read_stream(body)
    assert got["text"] == "ok", f"expected 'ok', got {got['text']!r}"
    assert got["done"] is True


def test_cut_off_stream_is_not_done():
    """A stream that stops without [DONE] returns what arrived, with done False and no finish_reason."""
    body = ROLE + event({"content": "half an ans"})
    got = read_stream(body)
    assert got == {"text": "half an ans", "pieces": 1, "finish_reason": None, "done": False}, f"got {got!r}"


def test_nothing_after_done_is_read():
    """Reading stops at [DONE]; anything after it is ignored."""
    body = ROLE + event({"content": "a"}) + event({}, "stop") + DONE + event({"content": "ghost"})
    got = read_stream(body)
    assert got["text"] == "a", f"text after [DONE] must be ignored, got {got['text']!r}"


def test_error_event_raises():
    """An error event raises RuntimeError with the server's message, even though the HTTP status was 200."""
    body = ROLE + 'data: {"error":{"message":"prompt is 3028 tokens, the limit is 1792"}}\n\n' + DONE
    try:
        got = read_stream(body)
    except RuntimeError as exc:
        assert "3028 tokens" in str(exc), f"the error should carry the server's message, got {exc!r}"
    else:
        raise AssertionError(f"expected RuntimeError for an error event, but got {got!r}")
