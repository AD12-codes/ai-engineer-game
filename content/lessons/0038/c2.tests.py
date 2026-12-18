from challenge import diagnose, percentile, summarise


def row(sent, answered, p50, p95):
    """A row as summarise returns it, built from the numbers in a load-test table."""
    dropped = sent - answered
    return {"sent": sent, "answered": answered, "dropped": dropped,
            "drop_rate": dropped / sent, "p50_ms": p50, "p95_ms": p95}


def test_percentile_nearest_rank():
    """percentile([10, 20, 30, 40], 50) is 20, and the input order does not matter."""
    got = percentile([40, 10, 30, 20], 50)
    assert got == 20, f"expected 20 (rank round(0.5 * 4) = 2 of the sorted values), got {got}"
    values = [40, 10, 30, 20]
    percentile(values, 95)
    assert values == [40, 10, 30, 20], "percentile must not reorder the caller's list: use sorted(), not .sort()"


def test_percentile_p95_of_twenty():
    """With 20 values the p95 is the 19th smallest, and one value is its own p50 and p95."""
    values = list(range(1, 21))
    got = percentile(values, 95)
    assert got == 19, f"rank round(0.95 * 20) = 19, so expected 19, got {got}"
    assert percentile([7.5], 50) == 7.5 and percentile([7.5], 95) == 7.5, "a single value is every percentile"
    low = percentile([3, 1, 2], 1)
    assert low == 1, f"the rank is never below 1, so p1 of three values is the smallest, got {low}"


def test_summarise_the_brief_example():
    """Four frames sent, three answered: the round trips are 2, 3 and 6 ms."""
    got = summarise([0, 10, 20, 30], [(1, 2), (2, 13), (4, 36)])
    want = {"sent": 4, "answered": 3, "dropped": 1, "drop_rate": 0.25, "p50_ms": 3, "p95_ms": 6}
    assert set(got) == set(want), f"expected the keys {sorted(want)}, got {sorted(got)}"
    for key, value in want.items():
        assert abs(got[key] - value) < 1e-9, f"{key}: expected {value}, got {got[key]}"


def test_summarise_matches_replies_by_seq():
    """A round trip is measured from the send time of that reply's own seq, not from its position."""
    sent = [0, 100, 200, 300, 400]
    replies = [(2, 105), (5, 409)]  # frames 1, 3 and 4 were dropped
    got = summarise(sent, replies)
    assert got["dropped"] == 3 and abs(got["drop_rate"] - 0.6) < 1e-9, f"3 of 5 dropped, got {got}"
    assert abs(got["p50_ms"] - 5) < 1e-9, f"round trips are 5 and 9 ms, so p50 is 5, got {got['p50_ms']} (did you use sent_ms[i] for the i-th reply?)"
    assert abs(got["p95_ms"] - 9) < 1e-9, f"p95 of [5, 9] is 9, got {got['p95_ms']}"


def test_summarise_with_nothing():
    """No replies gives percentiles of 0.0, and no frames at all gives a drop rate of 0.0."""
    got = summarise([0, 10], [])
    assert got["answered"] == 0 and got["dropped"] == 2, f"two sent, none answered, got {got}"
    assert got["drop_rate"] == 1.0, f"everything was dropped, so the rate is 1.0, got {got['drop_rate']}"
    assert got["p50_ms"] == 0.0 and got["p95_ms"] == 0.0, f"with no replies both percentiles are 0.0, got {got}"
    empty = summarise([], [])
    assert empty["drop_rate"] == 0.0, f"nothing sent must give 0.0, not a division by zero, got {empty['drop_rate']}"


def test_diagnose_the_real_model_is_healthy():
    """The lesson's fast model at 30 and 300 frames a second: nothing dropped, latency flat."""
    camera = row(150, 150, 0.54, 0.77)
    loaded = row(1500, 1500, 0.50, 0.74)
    got = diagnose(camera, loaded)
    assert got == "healthy", f"no drops and the same p95: expected 'healthy', got {got!r}"


def test_diagnose_latest_wins_is_dropping():
    """The lesson's 5 ms fake under latest-wins: many drops, round trip still about two predictions."""
    camera = row(150, 150, 5.62, 5.84)
    assert diagnose(camera, row(1500, 903, 6.88, 8.95)) == "dropping", "40% dropped with p95 at 1.5 times: 'dropping'"
    got = diagnose(camera, row(15000, 962, 10.85, 11.22))
    assert got == "dropping", f"94% dropped but p95 under 2 times camera speed: expected 'dropping', got {got!r}"


def test_diagnose_a_queue_is_queueing():
    """The lesson's queue version: p95 goes from 7 ms to nearly 2 seconds, so the answers are stale."""
    camera = row(150, 150, 5.61, 7.16)
    loaded = row(1500, 1031, 999.46, 1953.01)
    got = diagnose(camera, loaded)
    assert got == "queueing", f"p95 grew 270 times: expected 'queueing' even though frames are missing too, got {got!r}"
