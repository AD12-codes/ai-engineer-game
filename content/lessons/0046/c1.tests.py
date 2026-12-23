import hashlib

from challenge import break_even, is_held_out, split

PLAN = {
    "input_tokens": 2600, "output_tokens": 160, "queries_per_month": 20_000,
    "teacher": {"input_usd": 1.0, "output_usd": 4.0},
    "student": {"input_usd": 0.05, "output_usd": 0.2},
    "one_off_usd": 30.0, "monthly_fixed_usd": 2.0,
}
QUESTIONS = [f"What is rule number {n}?" for n in range(300)]


def expected(question: str, share: float = 0.2) -> bool:
    return hashlib.sha256(" ".join(question.lower().split()).encode("utf-8")).digest()[0] / 256 < share


def test_the_same_question_always_lands_on_the_same_side():
    """Asking twice gives the same answer, and case and spacing do not change it."""
    for question in QUESTIONS[:50]:
        first = is_held_out(question)
        assert is_held_out(question) == first, f"{question!r} changed sides between two calls; do not use random"
        messy = "  " + question.upper().replace(" ", "   ") + " "
        assert is_held_out(messy) == first, f"{messy!r} should land with {question!r}: normalise before hashing"


def test_it_follows_the_first_byte_of_sha256():
    """The decision is first digest byte / 256 < share, for the normalised question."""
    wrong = [q for q in QUESTIONS if is_held_out(q) != expected(q)]
    assert not wrong, f"{len(wrong)} of 300 questions disagree with the rule, for example {wrong[:2]!r}"
    assert is_held_out("anything", share=0.0) is False, "a share of 0 holds nothing out"
    assert is_held_out("anything", share=1.0) is True, "a share of 1 holds everything out"


def test_about_a_fifth_is_held_out():
    """Over 300 questions the held-out part is near 60, and a larger share holds out more."""
    train, held = split(QUESTIONS)
    assert len(train) + len(held) == 300, f"every question goes to exactly one side; got {len(train)} + {len(held)}"
    assert 35 <= len(held) <= 90, f"expected roughly a fifth of 300 held out, got {len(held)}"
    _, half = split(QUESTIONS, share=0.5)
    assert len(half) > len(held), f"share=0.5 should hold out more than share=0.2 ({len(half)} against {len(held)})"


def test_split_drops_repeats_and_empty_lines():
    """A repeat that differs only in case or spacing is dropped, as are blank lines; order is kept."""
    questions = ["What is A?", "", "what is  a?", "What is B?", "   ", "What is A?", "What is C?"]
    train, held = split(questions)
    both = train + held
    assert sorted(both) == ["What is A?", "What is B?", "What is C?"], f"expected the three first spellings, got {sorted(both)!r}"
    for part in (train, held):
        positions = [questions.index(q) for q in part]
        assert positions == sorted(positions), f"the original order must be kept within each list, got {part!r}"


def test_no_question_is_on_both_sides():
    """The training list and the held-out list never share a question."""
    train, held = split(QUESTIONS + QUESTIONS[:40])
    assert set(train).isdisjoint(held), "a question is in both lists: that is a leak"
    assert len(train) + len(held) == 300, f"the 40 repeats should have been dropped; got {len(train) + len(held)}"


def test_break_even_by_hand():
    """Teacher 0.00324, student 0.000162 per query: 650 queries cover a month, and 1 month repays the job."""
    got = break_even(PLAN)
    assert set(got) == {"saving_per_query", "queries_to_cover_month", "months_to_repay"}, f"wrong keys: {sorted(got)!r}"
    assert abs(got["saving_per_query"] - 0.003078) < 1e-9, f"expected a saving of 0.003078 per query, got {got['saving_per_query']!r}"
    assert got["queries_to_cover_month"] == 650, f"2.0 / 0.003078 is 649.8, rounded up is 650; got {got['queries_to_cover_month']!r}"
    assert got["months_to_repay"] == 1, f"20,000 queries save 59.56 a month, which repays 30 in 1 month; got {got['months_to_repay']!r}"


def test_low_volume_and_no_saving():
    """Below the monthly break-even the job is never repaid, and a student that is not cheaper gives None twice."""
    slow = break_even({**PLAN, "queries_per_month": 500})
    assert slow["queries_to_cover_month"] == 650 and slow["months_to_repay"] is None, f"500 queries a month never repay; got {slow!r}"
    longer = break_even({**PLAN, "queries_per_month": 1000})
    assert longer["months_to_repay"] == 28, f"1,000 queries save 1.078 a month: 30 / 1.078 rounds up to 28; got {longer['months_to_repay']!r}"
    same = break_even({**PLAN, "student": PLAN["teacher"]})
    assert same["queries_to_cover_month"] is None and same["months_to_repay"] is None, f"no saving means None for both; got {same!r}"
