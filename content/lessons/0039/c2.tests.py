from challenge import Prediction, call_cost, compare, route

# id, hand label, student label, student confidence, teacher label
SAMPLE = [
    ("f01", "focused", "focused", 0.97, "focused"),
    ("f02", "focused", "focused", 0.95, "focused"),
    ("f03", "slouch", "slouch", 0.81, "focused"),
    ("f04", "away", "away", 0.92, "away"),
    ("f05", "absent", "absent", 0.99, "absent"),
    ("f06", "down", "down", 0.88, "down"),
    ("f07", "down", "focused", 0.74, "down"),
    ("f08", "away", "away", 0.55, "away"),
    ("f09", "slouch", "focused", 0.48, "slouch"),
    ("f10", "down", "away", 0.41, "down"),
]


def rows(input_tokens=1500, output_tokens=40):
    return [{"hand": hand, "student": Prediction(label, confidence), "teacher": teacher,
             "input_tokens": input_tokens, "output_tokens": output_tokens}
            for _, hand, label, confidence, teacher in SAMPLE]


def close(a, b):
    return abs(a - b) < 1e-6


def test_a_sure_student_keeps_the_frame():
    """Confidence 0.93 against the default threshold of 0.6: the student labels the frame."""
    got = route(Prediction("focused", 0.93))
    assert got == "student", f"expected 'student', got {got!r}"


def test_an_unsure_student_asks_the_teacher():
    """Confidence 0.41 is below 0.6: the frame goes to the teacher."""
    got = route(Prediction("slouch", 0.41))
    assert got == "teacher", f"expected 'teacher', got {got!r}"


def test_exactly_the_threshold_is_sure_enough():
    """A confidence equal to the threshold stays with the student, and a custom threshold is used."""
    got = route(Prediction("away", 0.6))
    assert got == "student", f"confidence 0.6 at threshold 0.6 should be 'student', got {got!r}"
    got = route(Prediction("away", 0.7), threshold=0.8)
    assert got == "teacher", f"confidence 0.7 at threshold 0.8 should be 'teacher', got {got!r}"


def test_one_call_is_priced_per_million_tokens():
    """1,500 input tokens at $1 per million and 40 output tokens at $5 per million cost $0.0017."""
    got = call_cost(1500, 40, 1.0, 5.0)
    assert close(got, 0.0017), f"expected 0.0017 dollars, got {got!r} (did you divide by a million?)"


def test_teacher_only_calls_for_every_frame():
    """Teacher only: 9 of 10 agree with the hand labels, 7,200 calls an hour, $12.24."""
    got = compare(rows(), 1.0, 5.0)["teacher"]
    assert close(got["agreement"], 0.9), f"teacher agreement should be 0.9, got {got['agreement']!r}"
    assert close(got["teacher_calls"], 7200), f"expected 7,200 calls an hour, got {got['teacher_calls']!r}"
    assert close(got["cost"], 12.24), f"7,200 calls at $0.0017 is $12.24, got {got['cost']!r}"


def test_student_only_costs_no_tokens():
    """Student only: 7 of 10 agree, no teacher calls, no API cost."""
    got = compare(rows(), 1.0, 5.0)["student"]
    assert close(got["agreement"], 0.7), f"student agreement should be 0.7, got {got['agreement']!r}"
    assert close(got["teacher_calls"], 0), f"expected 0 calls, got {got['teacher_calls']!r}"
    assert close(got["cost"], 0), f"expected a cost of 0, got {got['cost']!r}"


def test_routed_pays_only_for_unsure_frames():
    """Routed at 0.6: three of ten frames go to the teacher, so 2,160 calls and $3.672 an hour, agreement 0.9."""
    got = compare(rows(), 1.0, 5.0)["routed"]
    assert close(got["teacher_calls"], 2160), f"3 of 10 frames routed is 2,160 calls an hour, got {got['teacher_calls']!r}"
    assert close(got["cost"], 3.672), f"2,160 calls at $0.0017 is $3.672, got {got['cost']!r}"
    assert close(got["agreement"], 0.9), (
        f"routed agreement should be 0.9 (f07 is sure and wrong, so it is never sent), got {got['agreement']!r}")


def test_a_higher_threshold_buys_agreement():
    """Routed at 0.8 also sends f07 to the teacher: agreement 1.0, 2,880 calls, $4.896."""
    got = compare(rows(), 1.0, 5.0, threshold=0.8)["routed"]
    assert close(got["agreement"], 1.0), f"expected agreement 1.0 at threshold 0.8, got {got['agreement']!r}"
    assert close(got["teacher_calls"], 2880), f"expected 2,880 calls, got {got['teacher_calls']!r}"
    assert close(got["cost"], 4.896), f"expected $4.896, got {got['cost']!r}"


def test_cost_uses_each_rows_own_tokens():
    """Rows differ in size: the routed cost adds up the tokens of the rows that were actually sent."""
    data = rows()
    for i, row in enumerate(data):
        row["input_tokens"] = 1000 if i < 7 else 2000   # the three unsure rows are the big ones
        row["output_tokens"] = 0
    got = compare(data, 1.0, 5.0, frames_per_hour=10)
    assert close(got["routed"]["cost"], 0.006), f"three calls of 2,000 tokens at $1 per million is $0.006, got {got['routed']['cost']!r}"
    assert close(got["teacher"]["cost"], 0.013), f"7 x 1,000 + 3 x 2,000 tokens is $0.013, got {got['teacher']['cost']!r}"
    assert close(got["routed"]["teacher_calls"], 3), f"with frames_per_hour=10 there are 3 calls, got {got['routed']['teacher_calls']!r}"
