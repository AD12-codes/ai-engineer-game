from challenge import Result, StreamError, read_stream, sse

EVENTS = [
    {"messageStart": {"role": "assistant"}},
    {"contentBlockDelta": {"delta": {"text": "The limit "}, "contentBlockIndex": 0}},
    {"contentBlockDelta": {"delta": {"text": "is 100000 [1]."}, "contentBlockIndex": 0}},
    {"contentBlockStop": {"contentBlockIndex": 0}},
    {"messageStop": {"stopReason": "end_turn"}},
    {"metadata": {"usage": {"inputTokens": 90, "outputTokens": 8, "totalTokens": 98}}},
]


def test_sse_frames_one_event():
    """sse("delta", {"text": "Hi"}) is an event line, a data line and a blank line."""
    got = sse("delta", {"text": "Hi"})
    want = 'event: delta\ndata: {"text": "Hi"}\n\n'
    assert got == want, f"expected {want!r}, got {got!r}"


def test_text_pieces_come_out_in_order():
    """Every contentBlockDelta with text is yielded, in order, before anything else."""
    got = list(read_stream(EVENTS))
    assert got[:2] == ["The limit ", "is 100000 [1]."], f"expected the two pieces first, got {got[:2]!r}"


def test_the_last_item_is_the_result():
    """After the pieces comes one Result with the joined text and the two token counts."""
    got = list(read_stream(EVENTS))
    want = Result("The limit is 100000 [1].", 90, 8)
    assert len(got) == 3, f"expected 2 pieces and 1 Result, got {len(got)} items: {got!r}"
    assert got[-1] == want, f"expected {want!r} last, got {got[-1]!r}"


def test_it_is_lazy():
    """The first piece is yielded before the second event is read from the stream."""
    read = []

    def source():
        for event in EVENTS:
            read.append(event)
            yield event

    stream = read_stream(source())
    first = next(stream)
    assert first == "The limit ", f"expected the first piece, got {first!r}"
    assert len(read) == 2, f"{len(read)} events had been read when the first piece came out; expected 2. Use yield inside the loop, not a list"


def test_deltas_without_text_yield_nothing():
    """A tool-input delta and an empty text delta are skipped, and do not end up in the text."""
    events = [
        {"contentBlockDelta": {"delta": {"toolUse": {"input": '{"q":'}}, "contentBlockIndex": 1}},
        {"contentBlockDelta": {"delta": {"text": ""}, "contentBlockIndex": 0}},
        {"contentBlockDelta": {"delta": {"text": "ok"}, "contentBlockIndex": 0}},
    ]
    got = list(read_stream(events))
    assert got == ["ok", Result("ok", 0, 0)], f"expected ['ok', Result('ok', 0, 0)], got {got!r}"


def test_no_metadata_means_zero_tokens():
    """A stream with no events still ends with a Result: empty text and zero tokens."""
    got = list(read_stream([]))
    assert got == [Result("", 0, 0)], f"expected [Result('', 0, 0)], got {got!r}"


def test_an_error_event_raises_after_the_pieces_so_far():
    """modelStreamErrorException raises StreamError; earlier pieces were already yielded, no Result follows."""
    events = [
        {"contentBlockDelta": {"delta": {"text": "The "}, "contentBlockIndex": 0}},
        {"modelStreamErrorException": {"message": "model timed out"}},
        {"contentBlockDelta": {"delta": {"text": "never"}, "contentBlockIndex": 0}},
    ]
    seen = []
    try:
        for item in read_stream(events):
            seen.append(item)
    except StreamError as error:
        assert str(error) == "model timed out", f"the error should carry the event's message, got {str(error)!r}"
    else:
        assert False, f"expected StreamError, but the stream finished with {seen!r}"
    assert seen == ["The "], f"expected only the piece before the error, got {seen!r}"
