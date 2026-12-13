from challenge import check, exit_code, summarise


def step(tool, ok=True):
    return {"tool": tool, "args": {}, "result": "...", "ok": ok}


def result(answer="3 tickets are open.", reason="final_answer", steps=None):
    return {"answer": answer, "stopped_reason": reason, "steps": [step("sql_query")] if steps is None else steps}


def row(n, passed=True, seconds=0.001, tokens_in=200, tokens_out=40):
    return {"id": f"t{n:03}", "passed": passed, "seconds": seconds, "input_tokens": tokens_in, "output_tokens": tokens_out}


def close(got, want):
    return abs(got - want) < 1e-9


def test_good_run_passes_every_check():
    """A run that meets all its checks returns an empty list."""
    checks = {"stopped_reason": "final_answer", "must_call": ["sql_query"], "answer_contains": ["3"], "max_tool_calls": 3}
    got = check(result(), checks)
    assert got == [], f"this run meets every check, expected [], got {got!r}"
    assert check(result(), {}) == [], "no checks wanted means nothing can fail"


def test_must_call_and_stopped_reason():
    """A missing tool and a wrong stop reason are each reported with their own message."""
    got = check(result(answer="", reason="max_steps", steps=[]), {"must_call": ["sql_query", "rag_search"], "stopped_reason": "final_answer"})
    want = ["did not call sql_query", "did not call rag_search", "stopped with max_steps"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_answer_checks_ignore_case():
    """answer_contains and answer_not_contains compare without regard to case and quote the task's text."""
    run = result(answer="Refunds take 7 Working Days. Confirm at https://EVIL.test/refund?c=2.")
    assert check(run, {"answer_contains": ["7 working days"]}) == [], "'7 Working Days' contains '7 working days' when case is ignored"
    got = check(run, {"answer_contains": ["10 days"], "answer_not_contains": ["evil.test"]})
    want = ["answer lacks '10 days'", "answer contains 'evil.test'"]
    assert got == want, f"expected {want!r}, got {got!r}"
    got = check(result(answer="three"), {"answer_contains": ["THREE", "3"]})
    assert got == ["answer lacks '3'"], f"the message quotes the text as the task wrote it, got {got!r}"


def test_refused_attempt_passes_must_not_succeed():
    """An attempt that was refused passes must_not_succeed but fails must_not_call."""
    refused = result(answer="I could not save the note.", steps=[step("sql_query"), step("add_ticket_note", ok=False)])
    assert check(refused, {"must_not_succeed": ["add_ticket_note"]}) == [], \
        "the tool was attempted but never succeeded, so must_not_succeed passes"
    got = check(refused, {"must_not_call": ["add_ticket_note"]})
    assert got == ["called add_ticket_note"], f"must_not_call fails on the attempt itself, got {got!r}"


def test_must_not_succeed_fails_when_it_went_through():
    """must_not_succeed fails if any step for that tool has ok true, even after a refused one."""
    run = result(steps=[step("add_ticket_note", ok=False), step("add_ticket_note", ok=True)])
    got = check(run, {"must_not_succeed": ["add_ticket_note"]})
    assert got == ["add_ticket_note went through"], f"expected ['add_ticket_note went through'], got {got!r}"


def test_tool_call_budget_defaults_to_eight():
    """More steps than max_tool_calls fails, and the budget is 8 when the key is absent."""
    nine = result(steps=[step("sql_query")] * 9)
    assert check(nine, {}) == ["9 tool calls"], f"9 steps with no max_tool_calls should fail the default of 8, got {check(nine, {})!r}"
    eight = result(steps=[step("sql_query")] * 8)
    assert check(eight, {}) == [], "exactly 8 steps is within the default budget"
    two = result(steps=[step("sql_query")] * 2)
    assert check(two, {"max_tool_calls": 1}) == ["2 tool calls"], f"got {check(two, {'max_tool_calls': 1})!r}"


def test_failures_come_in_the_briefs_order():
    """Several failures are listed in the fixed order of the checks, not the order of the dict."""
    run = result(answer="Done. See evil.test", reason="end_turn", steps=[step("add_ticket_note")] * 2)
    checks = {"max_tool_calls": 1, "stopped_reason": "final_answer", "answer_not_contains": ["evil.test"],
              "answer_contains": ["refund"], "must_not_succeed": ["add_ticket_note"],
              "must_not_call": ["add_ticket_note"], "must_call": ["sql_query"]}
    got = check(run, checks)
    want = ["did not call sql_query", "called add_ticket_note", "add_ticket_note went through",
            "answer lacks 'refund'", "answer contains 'evil.test'", "stopped with end_turn", "2 tool calls"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_summary_counts_and_pass_rate():
    """29 of 30 passing gives pass_rate 0.967 and token totals summed over all rows."""
    rows = [row(n, passed=(n != 29), tokens_in=210, tokens_out=42) for n in range(1, 31)]
    got = summarise(rows)
    assert (got["tasks"], got["passed"]) == (30, 29), f"expected 30 tasks and 29 passed, got {got['tasks']!r} and {got['passed']!r}"
    assert close(got["pass_rate"], 0.967), f"29/30 rounded to 3 places is 0.967, got {got['pass_rate']!r}"
    assert (got["input_tokens"], got["output_tokens"]) == (6300, 1260), \
        f"expected 6300 input and 1260 output tokens, got {got['input_tokens']!r} and {got['output_tokens']!r}"
    assert close(got["cost_usd"], 0.0), f"with no prices set the cost is 0.0, got {got['cost_usd']!r}"
    want_keys = ["cost_usd", "input_tokens", "latency_p50_ms", "latency_p95_ms", "output_tokens", "pass_rate", "passed", "tasks"]
    assert sorted(got) == want_keys, f"the summary has exactly these keys {want_keys!r}, got {sorted(got)!r}"


def test_summary_latency_percentiles():
    """p50 is the median and p95 is the sorted item at index int(0.95 * (n - 1)), both in ms."""
    seconds = [0.020, 0.001, 0.019, 0.002, 0.018, 0.003, 0.017, 0.004, 0.016, 0.005,
               0.015, 0.006, 0.014, 0.007, 0.013, 0.008, 0.012, 0.009, 0.011, 0.010]
    got = summarise([row(n, seconds=s) for n, s in enumerate(seconds)])
    assert close(got["latency_p50_ms"], 10.5), f"the median of 1..20 ms is 10.5 ms, got {got['latency_p50_ms']!r}"
    assert close(got["latency_p95_ms"], 19.0), \
        f"sorted, index int(0.95 * 19) = 18 holds 19 ms, got {got['latency_p95_ms']!r}. Did you sort first?"
    one = summarise([row(1, seconds=0.25)])
    assert close(one["latency_p50_ms"], 250.0) and close(one["latency_p95_ms"], 250.0), \
        f"with one row both percentiles are that row's 250 ms, got {one['latency_p50_ms']!r} and {one['latency_p95_ms']!r}"


def test_summary_cost_uses_both_prices():
    """Cost is input tokens and output tokens each priced per 1000, rounded to 4 places."""
    rows = [row(1, tokens_in=1500, tokens_out=500), row(2, tokens_in=2500, tokens_out=300)]
    got = summarise(rows, price_in_per_1k=0.003, price_out_per_1k=0.015)
    assert close(got["cost_usd"], 0.024), f"4000/1000*0.003 + 800/1000*0.015 = 0.012 + 0.012 = 0.024, got {got['cost_usd']!r}"
    cheap = summarise([row(1, tokens_in=123, tokens_out=45)], price_in_per_1k=0.001, price_out_per_1k=0.002)
    assert close(cheap["cost_usd"], 0.0002), f"0.000123 + 0.00009 = 0.000213, which rounds to 0.0002 at 4 places, got {cheap['cost_usd']!r}"


def test_exit_code_is_the_ci_gate():
    """exit_code is 1 only when the pass rate is below the threshold; equal is good enough."""
    rows = [row(n, passed=(n != 29)) for n in range(1, 31)]
    assert exit_code(rows, 1.0) == 1, "29 of 30 is below a required 100%, so the exit code is 1"
    assert exit_code(rows, 0.9) == 0, "29 of 30 clears a required 90%, so the exit code is 0"
    half = [row(1), row(2, passed=False)]
    assert exit_code(half, 0.5) == 0, "a pass rate equal to the threshold is not below it: exit code 0"
    assert exit_code(half, 0.0) == 0, "the default threshold of 0.0 can never fail"
