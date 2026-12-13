from challenge import daily_cost, estimate, replicas_needed


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def test_messages_per_day():
    """One million users, 5% active, 6 messages each: 300,000 messages a day."""
    got = estimate(1_000_000, 0.05, 6, 2500, 300)
    assert close(got["messages_per_day"], 300_000), f"expected 300,000 messages a day, got {got['messages_per_day']}"


def test_average_and_peak_rate():
    """300,000 a day is about 3.5 messages a second on average and about 17 at a 5x peak."""
    got = estimate(1_000_000, 0.05, 6, 2500, 300)
    assert close(got["avg_per_second"], 300_000 / 86_400), f"a day has 86,400 seconds; expected about 3.47, got {got['avg_per_second']}"
    assert close(got["peak_per_second"], 300_000 / 86_400 * 5), f"expected about 17.36 at the default 5x peak, got {got['peak_per_second']}"
    busier = estimate(1_000_000, 0.05, 6, 2500, 300, peak_factor=10)
    assert close(busier["peak_per_second"], 300_000 / 86_400 * 10), f"peak_factor=10 should double the peak, got {busier['peak_per_second']}"


def test_tokens_per_day():
    """2,500 tokens in and 300 out per message: 750 million input and 90 million output tokens a day."""
    got = estimate(1_000_000, 0.05, 6, 2500, 300)
    assert close(got["input_tokens_per_day"], 750e6), f"expected 750,000,000 input tokens, got {got['input_tokens_per_day']}"
    assert close(got["output_tokens_per_day"], 90e6), f"expected 90,000,000 output tokens, got {got['output_tokens_per_day']}"
    assert set(got) == {"messages_per_day", "avg_per_second", "peak_per_second", "input_tokens_per_day", "output_tokens_per_day"}, f"unexpected keys: {sorted(got)}"


def test_daily_cost_without_caching():
    """750 M input tokens at $1 per million plus 90 M output tokens at $5 per million is $1,200 a day."""
    got = daily_cost(750e6, 90e6, 1.0, 5.0)
    assert close(got, 1200.0), f"750 x 1 + 90 x 5 = 1,200 dollars, got {got}"
    got = daily_cost(600e6, 40e6, 2.0, 10.0)
    assert close(got, 1600.0), f"600 x 2 + 40 x 10 = 1,600 dollars, got {got}"


def test_daily_cost_with_a_cached_prefix():
    """When 40% of the input is a cached prefix billed at $0.10 per million, the day costs $930."""
    got = daily_cost(750e6, 90e6, 1.0, 5.0, cached_share=0.4, cached_input_price=0.1)
    assert close(got, 930.0), f"450 M at $1 + 300 M at $0.10 + 90 M at $5 = 930 dollars, got {got}"
    got = daily_cost(100e6, 10e6, 3.0, 15.0, cached_share=0.5, cached_input_price=0.3)
    assert close(got, 315.0), f"50 x 3 + 50 x 0.3 + 10 x 15 = 315 dollars, got {got}"


def test_context_is_the_bigger_lever():
    """At these prices, halving the context saves more than halving the answer."""
    base = daily_cost(750e6, 90e6, 1.0, 5.0)
    half_context = daily_cost(375e6, 90e6, 1.0, 5.0)
    half_answer = daily_cost(750e6, 45e6, 1.0, 5.0)
    assert close(half_context, 825.0) and close(half_answer, 975.0), f"expected 825 and 975, got {half_context} and {half_answer}"
    assert base - half_context > base - half_answer


def test_replicas_round_up_with_headroom():
    """Peak output of about 5,208 tokens a second, on servers good for 400 kept at 70%, needs 19 replicas."""
    peak = estimate(1_000_000, 0.05, 6, 2500, 300)["peak_per_second"]
    got = replicas_needed(peak, 300, 400.0)
    assert got == 19, f"5,208 / (400 x 0.7) is 18.6, which rounds up to 19, got {got!r}"
    assert isinstance(got, int), f"a number of machines is an int, got {type(got).__name__}"
    got = replicas_needed(peak, 300, 400.0, target_utilisation=1.0)
    assert got == 14, f"with no headroom 5,208 / 400 is 13.02, which still rounds up to 14, got {got!r}"


def test_replicas_exact_fit_and_minimum():
    """An exact fit is not rounded up further, and there is always at least one replica."""
    got = replicas_needed(4, 250, 400.0, target_utilisation=0.5)
    assert got == 5, f"1,000 tokens a second over 200 usable is exactly 5, got {got!r}"
    got = replicas_needed(0.1, 100, 500.0)
    assert got == 1, f"a tiny load still needs one server, got {got!r}"
    got = replicas_needed(0, 100, 500.0)
    assert got == 1, f"no load at all still needs one server to be there, got {got!r}"
