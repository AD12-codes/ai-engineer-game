from challenge import Mailbox, serve


def camera(frames, every_ms):
    """Frames 1..frames, one every `every_ms` milliseconds, the first at `every_ms`."""
    return [(every_ms * seq, seq) for seq in range(1, frames + 1)]


def test_put_then_take():
    """What you put is what you take, and a second take finds the mailbox empty."""
    box = Mailbox()
    assert box.take() is None, "a new mailbox is empty, so take() should return None"
    box.put("a")
    got = box.take()
    assert got == "a", f"expected 'a', got {got!r}"
    again = box.take()
    assert again is None, f"take() empties the mailbox, so the second take should be None, got {again!r}"
    assert box.dropped == 0, f"nothing was overwritten, but dropped is {box.dropped}"


def test_newest_overwrites_and_counts():
    """Three puts with no take leave only the newest, and count two drops."""
    box = Mailbox()
    for item in ("a", "b", "c"):
        box.put(item)
    got = box.take()
    assert got == "c", f"the newest item wins: expected 'c', got {got!r}"
    assert box.dropped == 2, f"'a' and 'b' were overwritten, so dropped should be 2, got {box.dropped}"


def test_a_taken_item_is_not_a_drop():
    """An item that was taken in time is not counted when the next one arrives."""
    box = Mailbox()
    box.put(1)
    box.take()
    box.put(2)
    assert box.dropped == 0, f"item 1 was taken before item 2 arrived, so dropped should be 0, got {box.dropped}"
    assert box.take() == 2


def test_falsy_items_still_count():
    """An item such as 0 is a real item: overwriting it is a drop, and take() returns it."""
    box = Mailbox()
    box.put(0)
    box.put(5)
    assert box.dropped == 1, f"0 was waiting and got overwritten, so dropped should be 1, got {box.dropped} (do not test the item with `if item:`)"
    box.take()
    box.put(0)
    got = box.take()
    assert got == 0, f"expected the item 0 back, got {got!r}"


def test_a_fast_model_answers_everything():
    """When predictions are quicker than the gap between frames, nothing is dropped."""
    answers, dropped = serve(camera(5, 100), 10)
    want = [(1, 110), (2, 210), (3, 310), (4, 410), (5, 510)]
    assert answers == want, f"expected {want}, got {answers}"
    assert dropped == 0, f"expected no drops, got {dropped}"


def test_the_brief_example():
    """A frame that arrives at the very moment the worker is free overwrites the one waiting."""
    got = serve([(0, 1), (50, 2), (100, 3)], 100)
    want = ([(1, 100), (3, 200)], 1)
    assert got == want, f"expected {want}, got {got}"


def test_the_lesson_run():
    """The lesson's slow model: 40 frames at 30 a second, 100 ms each, answers every third frame and the last."""
    answers, dropped = serve(camera(40, 33), 100)
    seqs = [seq for seq, _ in answers]
    want = [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40]
    assert seqs == want, f"expected answers for {want}, got {seqs}"
    assert dropped == 26, f"40 frames, 14 answered: expected 26 dropped, got {dropped}"


def test_answers_never_go_stale():
    """Under heavy overload every answer is still at most two predictions old."""
    arrivals = camera(3000, 1)  # a frame every millisecond for three seconds
    answers, dropped = serve(arrivals, 50)
    arrived = {seq: t for t, seq in arrivals}
    worst = max(finished - arrived[seq] for seq, finished in answers)
    assert worst <= 100, f"the oldest answer was {worst} ms old; with a 50 ms model it should never pass 100 ms"
    assert len(answers) + dropped == 3000, f"every frame is answered or dropped: {len(answers)} + {dropped} is not 3000"
    assert answers[-1][0] == 3000, f"the last frame is always answered, got seq {answers[-1][0]}"
