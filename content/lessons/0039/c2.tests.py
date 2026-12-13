from challenge import (api_cost_per_1000, break_even_tickets_per_hour, route_triage,
                       self_hosted_cost_per_1000)

TRIAGE = {"intent": "refund", "priority": "high", "product": None, "summary": "Wants a refund."}


def backend(result):
    """A fake backend that always returns `result` and counts its calls."""
    def call(text):
        call.texts.append(text)
        return dict(result)
    call.texts = []
    return call


def close(a, b):
    return abs(a - b) < 1e-9


def test_small_model_answers_when_it_can():
    """When tinyserve returns a triage, that is the answer, marked backend 'tinyserve', and the large model is never called."""
    small, large = backend(TRIAGE | {"model": "tinyserve-triage"}), backend(TRIAGE | {"model": "large"})
    got = route_triage("Refund me.", small, large)
    assert got == TRIAGE | {"model": "tinyserve-triage", "backend": "tinyserve"}, f"got {got!r}"
    assert large.texts == [], f"the large model costs money; it must not be called when the small one succeeded (called {len(large.texts)} times)"


def test_falls_back_when_the_server_is_down():
    """When tinyserve returns an error, the large model answers and the reason for the fallback is recorded."""
    small = backend({"error": "tinyserve unavailable: ConnectError"})
    large = backend(TRIAGE | {"model": "large"})
    got = route_triage("Refund me.", small, large)
    want = TRIAGE | {"model": "large", "backend": "large", "fallback_reason": "tinyserve unavailable: ConnectError"}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_falls_back_on_an_invalid_reply_with_the_same_text():
    """An invalid triage from tinyserve also falls back, and the large model gets the ticket unchanged."""
    small = backend({"error": "tinyserve returned an invalid triage", "raw": "Sure!"})
    large = backend(TRIAGE)
    ticket = "hi, billed twice for PayLeaf.  pls fix"
    got = route_triage(ticket, small, large)
    assert got.get("backend") == "large", f"expected the large backend, got {got!r}"
    assert got.get("fallback_reason") == "tinyserve returned an invalid triage", f"got {got!r}"
    assert "raw" not in got and "error" not in got, f"the small model's error fields must not leak into a good answer, got {got!r}"
    assert small.texts == [ticket] and large.texts == [ticket], f"both backends should see the ticket unchanged, got {small.texts!r} and {large.texts!r}"


def test_both_failing_is_one_honest_error():
    """When both backends return errors, the result is a single error naming what was tried."""
    got = route_triage("x", backend({"error": "tinyserve unavailable: ConnectError"}), backend({"error": "throttled"}))
    assert got == {"error": "triage unavailable", "tried": ["tinyserve", "large"]}, f"got {got!r}"


def test_api_cost_per_1000():
    """Pay-per-token: tokens times price per million, for 1,000 tickets."""
    got = api_cost_per_1000(150, 40, 1.0, 5.0)
    assert close(got, 0.35), f"150 in at $1/M plus 40 out at $5/M is $0.00035 a ticket, $0.35 per 1,000; got {got}"
    got = api_cost_per_1000(2000, 100, 1.0, 5.0)
    assert close(got, 2.5), f"lesson 22's check, $0.0025 a call, is $2.50 per 1,000; got {got}"


def test_self_hosted_cost_per_1000():
    """Self-hosted: the hourly price spread over the tickets a busy machine handles in an hour."""
    got = self_hosted_cost_per_1000(0.36, 2.0)
    assert close(got, 0.2), f"2 s a ticket is 1,800 an hour; $0.36 / 1,800 x 1,000 = $0.20; got {got}"
    got = self_hosted_cost_per_1000(0.2, 1.5)
    assert close(got, 0.2 / 2400 * 1000), f"expected about 0.0833, got {got}"


def test_break_even_volume():
    """Break-even is the hourly volume at which the machine's price equals the API bill for those tickets."""
    got = break_even_tickets_per_hour(0.35, 0.2, 1.5)
    assert got is not None and abs(got - 571.4285714285714) < 1e-6, f"$0.20 an hour / $0.00035 a ticket is about 571.4 tickets an hour, got {got}"
    got = break_even_tickets_per_hour(2.5, 0.36, 2.0)
    assert got is not None and abs(got - 144.0) < 1e-6, f"expected 144 tickets an hour, got {got}"


def test_break_even_can_be_out_of_reach():
    """If the machine cannot process enough tickets in an hour to reach break-even, the answer is None."""
    got = break_even_tickets_per_hour(0.35, 0.2, 9.0)
    assert got is None, f"at 9 s a ticket the machine handles 400 an hour but needs about 571 to pay for itself; expected None, got {got}"
