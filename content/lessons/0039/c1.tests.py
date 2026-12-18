import challenge
from challenge import AttentionGate, lab_step


def run(gate, readings):
    return [gate.feed(t, state) for t, state in readings]


def face(nose_x):
    """A made-up face: eyes level at x = 0.4 and 0.6, nose tip at nose_x."""
    points = [[0.5, 0.5, 0.0] for _ in range(478)]
    points[33] = [0.4, 0.4, 0.0]
    points[263] = [0.6, 0.4, 0.0]
    points[1] = [nose_x, 0.5, 0.0]
    return {"landmarks": points, "blendshapes": {}}


def test_starts_closed():
    """A new gate is closed, and one focused reading is not enough to open it."""
    gate = AttentionGate()
    got = gate.feed(0.0, "focused")
    assert got == "closed", f"the first reading should give 'closed', got {got!r}"
    assert gate.is_open is False, f"is_open should be False after one reading, got {gate.is_open!r}"


def test_opens_after_half_a_second():
    """Focused at 0.0, 0.25 and 0.5 seconds: the gate opens on the reading at 0.5."""
    got = run(AttentionGate(), [(0.0, "focused"), (0.25, "focused"), (0.5, "focused"), (0.75, "focused")])
    want = ["closed", "closed", "open", "open"]
    assert got == want, f"expected {want}, got {got}"


def test_returns_only_open_or_closed():
    """feed returns the strings "open" and "closed", and is_open agrees with them."""
    gate = AttentionGate()
    for t, state in [(0.0, "focused"), (0.5, "focused"), (1.0, "away"), (3.0, "away")]:
        got = gate.feed(t, state)
        assert got in ("open", "closed"), f"feed must return 'open' or 'closed', got {got!r}"
        assert gate.is_open == (got == "open"), f"is_open is {gate.is_open!r} but feed returned {got!r}"


def test_a_broken_run_starts_again():
    """An "away" in the middle of the half second resets the count: 0.5 s must pass again from the next focused."""
    got = run(AttentionGate(), [(0.0, "focused"), (0.25, "focused"), (0.375, "away"),
                                (0.5, "focused"), (0.75, "focused"), (1.0, "focused")])
    want = ["closed", "closed", "closed", "closed", "closed", "open"]
    assert got == want, f"the run restarted at 0.5, so it opens at 1.0; expected {want}, got {got}"


def test_a_glance_away_does_not_close():
    """Open, then 1.5 seconds of "away" and "down", then focused again: the gate stays open throughout."""
    gate = AttentionGate()
    run(gate, [(0.0, "focused"), (0.5, "focused")])
    got = run(gate, [(1.0, "away"), (2.0, "down"), (2.5, "focused"), (4.0, "away"), (5.5, "focused")])
    assert got == ["open"] * 5, f"no run of not-focused reached 2 s, expected all 'open', got {got}"


def test_two_seconds_of_anything_else_closes():
    """The labels "away", "slouch" and None make one run of not-focused: 2 seconds of it closes the gate."""
    gate = AttentionGate()
    run(gate, [(0.0, "focused"), (0.5, "focused")])
    got = run(gate, [(10.0, "away"), (11.0, "slouch"), (11.75, None), (12.0, "absent"), (12.25, "away")])
    want = ["open", "open", "open", "closed", "closed"]
    assert got == want, f"the run began at 10.0, so it closes at 12.0; expected {want}, got {got}"


def test_reopening_needs_the_full_delay_again():
    """After closing, old focused time does not count: the gate needs a fresh half second."""
    gate = AttentionGate()
    run(gate, [(0.0, "focused"), (0.5, "focused"), (1.0, "away"), (3.0, "away")])
    got = run(gate, [(3.25, "focused"), (3.5, "focused"), (3.75, "focused")])
    want = ["closed", "closed", "open"]
    assert got == want, f"expected {want} after the gate closed at 3.0, got {got}"


def test_time_is_measured_not_frames():
    """Thirty focused readings inside 0.3 s do not open the gate; two readings 0.75 s apart do."""
    fast = AttentionGate()
    got = [fast.feed(i * 0.01, "focused") for i in range(30)]
    assert set(got) == {"closed"}, "30 readings in 0.3 s opened the gate: count time, not readings"
    slow = AttentionGate()
    got = run(slow, [(5.0, "focused"), (5.75, "focused")])
    assert got == ["closed", "open"], f"two readings 0.75 s apart should open it, got {got}"


def test_custom_delays():
    """AttentionGate(1000, 250) opens after a full second and closes after a quarter of one."""
    gate = AttentionGate(open_after_ms=1000, close_after_ms=250)
    got = run(gate, [(0.0, "focused"), (0.5, "focused"), (1.0, "focused"), (1.5, "away"), (1.75, "away")])
    want = ["closed", "closed", "open", "open", "closed"]
    assert got == want, f"expected {want}, got {got}"


def test_lab_step_drives_the_gate():
    """The given lab_step feeds your gate from camera frames: no face stays closed, a face looking ahead opens it."""
    challenge._gate = None
    got = [lab_step({"t": 0.125 * i, "faces": []}) for i in range(10)]
    assert set(got) == {"closed"}, f"frames with no face should all give 'closed', got {got}"
    got = [lab_step({"t": 2.0 + 0.25 * i, "faces": [face(0.5)]}) for i in range(4)]
    assert got == ["closed", "closed", "open", "open"], f"a face looking ahead should open the gate after 0.5 s, got {got}"
    got = lab_step({"t": 3.0, "faces": [face(0.6)]})
    assert got == "open", f"one frame of a turned head is only a glance, expected 'open', got {got!r}"
    got = lab_step({"t": 5.25, "faces": [face(0.6)]})
    assert got == "closed", f"a head turned for more than 2 s should close the gate, got {got!r}"
