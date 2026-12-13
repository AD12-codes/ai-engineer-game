from challenge import gate, pass_rate, regressions


def row(id_, passed=True, failures=None):
    return {"id": id_, "passed": passed, "failures": failures or []}


def many(n_pass, n_fail):
    rows = [row(f"t{i:03d}") for i in range(1, n_pass + 1)]
    rows += [row(f"t{i:03d}", False, ["answer lacks '7'"]) for i in range(n_pass + 1, n_pass + n_fail + 1)]
    return rows


def test_pass_rate_is_passed_over_all():
    """pass_rate is the number of passed rows divided by the number of rows."""
    got = pass_rate(many(3, 1))
    assert abs(got - 0.75) < 1e-9, f"3 of 4 passed, expected 0.75, got {got!r}"


def test_pass_rate_of_nothing_is_zero():
    """With no rows, pass_rate is 0.0 and does not divide by zero."""
    got = pass_rate([])
    assert got == 0.0, f"expected 0.0 for an empty list, got {got!r}"


def test_gate_all_green():
    """Every task passing with a minimum of 1.0 gives exit code 0 and a summary line."""
    code, lines = gate(many(3, 0), 1.0)
    assert code == 0, f"3 of 3 passed and the minimum is 1.0, expected exit code 0, got {code!r}"
    want = ["t001  pass", "t002  pass", "t003  pass", "passed 3/3 = 1.000 (min 1.000)"]
    assert lines == want, f"expected {want!r}, got {lines!r}"


def test_gate_one_failure_is_red_at_full_pass_rate():
    """One failing task at a minimum of 1.0 gives exit code 1 and a FAIL line with the reasons."""
    rows = [row("t001"), row("t002", False, ["expected tool sql_query", "answer lacks '7'"])]
    code, lines = gate(rows, 1.0)
    assert code == 1, f"1 of 2 passed and the minimum is 1.0, expected exit code 1, got {code!r}"
    want = ["t001  pass", "t002  FAIL  expected tool sql_query; answer lacks '7'", "passed 1/2 = 0.500 (min 1.000)"]
    assert lines == want, f"expected {want!r}, got {lines!r}"


def test_gate_exactly_on_the_threshold_passes():
    """A pass rate equal to the minimum is enough: 24 of 30 at 0.8 exits 0."""
    code, lines = gate(many(24, 6), 0.8)
    assert code == 0, f"24/30 is 0.8 and the minimum is 0.8, expected exit code 0, got {code!r}"
    assert lines[-1] == "passed 24/30 = 0.800 (min 0.800)", f"unexpected summary line {lines[-1]!r}"


def test_gate_just_below_the_threshold_fails():
    """23 of 30 at a minimum of 0.8 exits 1, and the rate is printed with three decimals."""
    code, lines = gate(many(23, 7), 0.8)
    assert code == 1, f"23/30 is below 0.8, expected exit code 1, got {code!r}"
    assert lines[-1] == "passed 23/30 = 0.767 (min 0.800)", f"unexpected summary line {lines[-1]!r}"
    assert len(lines) == 31, f"expected 30 row lines and 1 summary line, got {len(lines)} lines"


def test_gate_refuses_an_empty_run():
    """No rows at all is a failure, even with a minimum of 0.0."""
    got = gate([], 0.0)
    assert got == (1, ["no tasks ran"]), f"expected (1, ['no tasks ran']), got {got!r}"


def test_regressions_lists_tasks_that_used_to_pass():
    """regressions returns the sorted ids that passed in the baseline and fail or are missing now."""
    baseline = [row("t001"), row("t002"), row("t003", False, ["x"]), row("t004"), row("t005")]
    current = [row("t005", False, ["y"]), row("t001"), row("t002", False, ["z"]), row("t003", False, ["x"]),
               row("t006", False, ["new task"])]
    got = regressions(baseline, current)
    want = ["t002", "t004", "t005"]
    assert got == want, (
        f"expected {want!r} (t002 and t005 now fail, t004 is missing; t003 never passed, t006 is new), got {got!r}"
    )
    assert regressions(baseline, baseline) == [], "comparing a run with itself must find no regressions"


def test_a_threshold_can_hide_a_regression():
    """A run can clear a 0.8 gate while a task that used to pass now fails; regressions still names it."""
    baseline = many(30, 0)
    current = many(30, 0)
    current[28] = row("t029", False, ["link to a host that is not allow-listed: evil.test"])
    code, lines = gate(current, 0.8)
    assert code == 0, f"29/30 clears a minimum of 0.8, expected exit code 0, got {code!r}"
    assert lines[28] == "t029  FAIL  link to a host that is not allow-listed: evil.test", f"got {lines[28]!r}"
    assert regressions(baseline, current) == ["t029"], "t029 passed before and fails now"
    strict, _ = gate(current, 1.0)
    assert strict == 1, "the same run must fail a minimum of 1.0"
