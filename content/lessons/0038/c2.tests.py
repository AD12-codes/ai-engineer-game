from challenge import simulate, summarise


def close(a, b):
    return abs(a - b) < 1e-9


def rows_close(got, want):
    return len(got) == len(want) and all(close(g, w) for row_g, row_w in zip(got, want) for g, w in zip(row_g, row_w))


def test_one_client_one_slot_never_waits():
    """With one client and one slot, every request sees its first token after first_token_s and finishes after answer_s."""
    got = simulate(3, 1, 1, 1.0, 0.25)
    want = [(0.25, 1.0, 1.0), (0.25, 1.0, 2.0), (0.25, 1.0, 3.0)]
    assert rows_close(got, want), f"expected {want}, got {got}"


def test_second_client_queues_behind_the_first():
    """Two clients and one slot: after the first request, each one waits a whole answer before its own starts."""
    got = simulate(5, 2, 1, 1.0, 0.25)
    want = [(0.25, 1.0, 1.0), (1.25, 2.0, 2.0), (1.25, 2.0, 3.0), (1.25, 2.0, 4.0), (1.25, 2.0, 5.0)]
    assert rows_close(got, want), f"expected {want}, got {got}"


def test_enough_slots_means_no_queue():
    """Four clients and four slots: nobody waits, and 8 requests finish in two answers' time."""
    got = simulate(8, 4, 4, 0.5, 0.1)
    assert all(close(r[0], 0.1) and close(r[1], 0.5) for r in got), f"every request should have ttft 0.1 and total 0.5, got {got}"
    assert close(max(r[2] for r in got), 1.0), f"the last request should finish at 1.0 s, got {max(r[2] for r in got)}"


def test_three_clients_two_slots():
    """Three clients and two slots: the request that finds both slots busy waits, the others do not."""
    got = simulate(6, 3, 2, 1.0, 0.5)
    want = [(0.5, 1.0, 1.0), (0.5, 1.0, 1.0), (1.5, 2.0, 2.0), (0.5, 1.0, 2.0), (1.5, 2.0, 3.0), (0.5, 1.0, 3.0)]
    assert rows_close(got, want), f"expected {want}, got {got}"


def test_summarise_by_hand():
    """summarise reports wall time, nearest-rank percentiles and both throughputs."""
    results = [(0.1, 1.0, 1.0), (0.2, 2.0, 2.0), (0.3, 3.0, 3.0), (0.4, 4.0, 4.0)]
    got = summarise(results, tokens_per_answer=10)
    want = {"wall": 4.0, "ttft_p50": 0.2, "ttft_p95": 0.4, "total_p50": 2.0, "total_p95": 4.0,
            "tokens_per_s": 10.0, "requests_per_s": 1.0}
    assert set(got) == set(want), f"expected keys {sorted(want)}, got {sorted(got)}"
    for key in want:
        assert close(got[key], want[key]), f"{key}: expected {want[key]}, got {got[key]}"


def test_lesson_run_one_slot_four_clients():
    """The lesson's run (40 requests, 4 clients, 1 slot, 130 ms answers): first token near 400 ms, about 100 tokens per second."""
    s = summarise(simulate(40, 4, 1, 0.13, 0.01), tokens_per_answer=13)
    assert abs(s["ttft_p50"] - 0.40) < 1e-6, f"three answers of queueing plus 10 ms is 0.40 s, got {s['ttft_p50']}"
    assert abs(s["total_p50"] - 0.52) < 1e-6, f"expected a p50 total of 0.52 s, got {s['total_p50']}"
    assert abs(s["wall"] - 5.2) < 1e-6, f"40 answers one after another take 5.2 s, got {s['wall']}"
    assert abs(s["tokens_per_s"] - 100.0) < 1e-6, f"expected 100 tokens per second, got {s['tokens_per_s']}"


def test_more_clients_same_throughput_longer_wait():
    """Doubling the clients on one slot leaves throughput where it was and makes the first token later."""
    four = summarise(simulate(40, 4, 1, 0.13, 0.01), tokens_per_answer=13)
    eight = summarise(simulate(40, 8, 1, 0.13, 0.01), tokens_per_answer=13)
    assert abs(four["tokens_per_s"] - eight["tokens_per_s"]) < 1e-6, f"throughput should not move: {four['tokens_per_s']} against {eight['tokens_per_s']}"
    assert abs(eight["ttft_p50"] - 0.92) < 1e-6, f"seven answers of queueing plus 10 ms is 0.92 s, got {eight['ttft_p50']}"


def test_four_slots_quadruple_the_fake():
    """Four slots on the sleeping fake: four times the throughput, and a queue only from the fifth client on."""
    s4 = summarise(simulate(40, 4, 4, 0.13, 0.01), tokens_per_answer=13)
    s8 = summarise(simulate(40, 8, 4, 0.13, 0.01), tokens_per_answer=13)
    assert abs(s4["tokens_per_s"] - 400.0) < 1e-6, f"expected 400 tokens per second, got {s4['tokens_per_s']}"
    assert abs(s4["ttft_p50"] - 0.01) < 1e-6, f"with a slot each nobody queues, got ttft {s4['ttft_p50']}"
    assert abs(s8["ttft_p50"] - 0.14) < 1e-6, f"eight clients on four slots wait one answer: 0.14 s, got {s8['ttft_p50']}"
