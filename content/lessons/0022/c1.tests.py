from challenge import cost_usd, percentile, summarise

PRICES = {"per_tokens": 1_000_000, "input_usd": 1.0, "output_usd": 5.0}


def close(got, want, tol=1e-9):
    return isinstance(got, (int, float)) and abs(got - want) <= tol


def test_median_of_four():
    """percentile([10, 20, 30, 40], 50) is 20: rank round(0.5 * 4) = 2."""
    got = percentile([10, 20, 30, 40], 50)
    assert got == 20, f"expected 20 (the value at rank 2), got {got!r}"


def test_percentile_sorts_a_copy():
    """Unsorted input gives the same answer, and the caller's list is left as it was."""
    values = [40, 10, 30, 20]
    got = percentile(values, 50)
    assert got == 20, f"expected 20 from [40, 10, 30, 20], got {got!r}. Did you sort first?"
    assert values == [40, 10, 30, 20], f"the caller's list was reordered to {values!r}; use sorted(), not .sort()"


def test_p95_of_twenty_is_the_nineteenth_value():
    """With 20 values, p95 is the 19th smallest, so exactly one in twenty is slower."""
    values = list(range(100, 2100, 100))  # 100, 200, ..., 2000
    got = percentile(values, 95)
    assert got == 1900, f"expected 1900 (rank round(0.95 * 20) = 19), got {got!r}"


def test_rank_is_never_below_one():
    """A tiny percentile of a short list still returns the smallest value, not the largest."""
    got = percentile([7, 3, 5], 1)
    assert got == 3, f"round(0.01 * 3) is 0; rank 0 must become rank 1 (the smallest, 3). Got {got!r}"
    assert percentile([42], 95) == 42, "a single value is every percentile of itself"
    assert percentile([1, 2, 3], 100) == 3, "p100 is the largest value"


def test_rank_uses_pythons_round():
    """percentile([10, 20, 30, 40, 50], 50) is 20, because Python's round(2.5) is 2."""
    got = percentile([10, 20, 30, 40, 50], 50)
    assert got == 20, (
        f"the brief fixes the rank as round(p / 100 * n) with Python's built-in round, "
        f"and round(2.5) is 2, so the answer is 20. Got {got!r}"
    )


def test_cost_of_one_call():
    """2,000 input and 100 output tokens at $1 and $5 per million cost $0.0025."""
    got = cost_usd(2000, 100, PRICES)
    assert close(got, 0.0025), f"expected 0.0025 = (2000 * 1 + 100 * 5) / 1,000,000, got {got!r}"


def test_cost_respects_per_tokens():
    """The same prices quoted per 1,000 tokens give a bill 1,000 times larger."""
    per_thousand = {"per_tokens": 1000, "input_usd": 1.0, "output_usd": 5.0}
    got = cost_usd(2000, 100, per_thousand)
    assert close(got, 2.5), f"expected 2.5 when prices are per 1,000 tokens, got {got!r}. Divide by prices['per_tokens']."


ROWS = [
    {"event": "ask", "input_tokens": 2000, "output_tokens": 100, "latency_ms": 2000, "abstained": False},
    {"event": "search", "latency_ms": 40},
    {"event": "ask", "input_tokens": 3000, "output_tokens": 200, "latency_ms": 4000, "abstained": False},
    {"event": "ask", "input_tokens": 2500, "output_tokens": 150, "latency_ms": 3000, "abstained": True},
    {"event": "ask", "input_tokens": 2500, "output_tokens": 150, "latency_ms": 2500, "abstained": False},
]


def test_summary_counts_only_ask_rows():
    """Rows whose event is not "ask" are ignored: 4 queries, not 5."""
    got = summarise(ROWS, PRICES)
    assert got["queries"] == 4, f"expected 4 ask rows, got {got['queries']!r}. The search row has no token counts."


def test_summary_latency_percentiles():
    """p50 and p95 come from latency_ms through percentile()."""
    got = summarise(ROWS, PRICES)
    assert got["p50_ms"] == 2500, f"latencies sorted are [2000, 2500, 3000, 4000]; p50 is 2500, got {got['p50_ms']!r}"
    assert got["p95_ms"] == 4000, f"p95 of four values is the 4th (round(3.8) = 4): 4000, got {got['p95_ms']!r}"


def test_summary_cost_figures():
    """Mean cost per query is $0.00325, so 1,000 queries cost $3.25, and input is 10/13 of the bill."""
    got = summarise(ROWS, PRICES)
    assert close(got["cost_per_query"], 0.00325), f"expected mean cost 0.00325, got {got['cost_per_query']!r}"
    assert close(got["cost_per_1000"], 3.25, 1e-6), f"expected 3.25 per 1,000 queries, got {got['cost_per_1000']!r}"
    assert close(got["input_share"], 10 / 13), (
        f"input cost is 10,000 tokens * $1 / 1M = $0.01 of a $0.013 bill: 0.769..., got {got['input_share']!r}"
    )
