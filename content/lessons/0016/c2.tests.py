from challenge import GoldenItem, Response, Verdict, judge_answers

ABSTAIN = "I don't know based on the provided documents."
KEYS = {
    "faithfulness", "answer_relevance", "judged", "judge_errors",
    "abstained_when_answerable", "abstained_when_unanswerable",
}


def item(n: int, answerable: bool = True) -> GoldenItem:
    return GoldenItem(id=f"q{n}", question=f"question {n}", answerable=answerable)


def asker(answers: dict):
    """Fake service: answers maps a question to its answer text, or to None to abstain."""
    asked = []

    def ask(question):
        asked.append(question)
        text = answers[question]
        return Response(answer=ABSTAIN, abstained=True) if text is None else Response(answer=text, abstained=False)

    ask.asked = asked
    return ask


def judger(verdicts: dict):
    """Fake judge: verdicts maps an answer text to a Verdict, or to None to raise ValueError."""
    calls = []

    def judge(question, answer):
        calls.append((question, answer))
        verdict = verdicts[answer]
        if verdict is None:
            raise ValueError("no JSON object in judge reply: 'not json at all'")
        return verdict

    judge.calls = calls
    return judge


def check(report, key, want):
    got = report[key]
    if want is None:
        assert got is None, f"{key} has nothing to average, expected None, got {got!r}"
    elif isinstance(want, float):
        assert isinstance(got, (int, float)) and not isinstance(got, bool) and abs(got - want) < 1e-9, f"{key}: expected {want!r}, got {got!r}"
    else:
        assert got == want, f"{key}: expected {want!r}, got {got!r}"


def test_report_has_the_six_keys():
    """Two judged answers give their mean faithfulness and relevance, under exactly six keys."""
    ask = asker({"question 1": "a1", "question 2": "a2"})
    judge = judger({"a1": Verdict(1.0, True), "a2": Verdict(0.5, False)})
    report = judge_answers([item(1), item(2)], ask, judge)
    assert isinstance(report, dict), f"expected a dict, got {type(report).__name__}"
    assert set(report) == KEYS, f"unexpected keys: {sorted(report)}"
    check(report, "faithfulness", 0.75)
    check(report, "answer_relevance", 0.5)
    check(report, "judged", 2)
    check(report, "judge_errors", 0)
    check(report, "abstained_when_answerable", 0.0)


def test_each_question_is_asked_once_and_judged_with_its_answer():
    """ask runs once per item, in order, and judge receives the question with the answer it got."""
    ask = asker({"question 1": "a1", "question 2": "a2"})
    judge = judger({"a1": Verdict(1.0, True), "a2": Verdict(1.0, True)})
    judge_answers([item(1), item(2)], ask, judge)
    assert ask.asked == ["question 1", "question 2"], f"ask was called with {ask.asked!r}"
    assert judge.calls == [("question 1", "a1"), ("question 2", "a2")], f"judge was called with {judge.calls!r}"


def test_abstained_answers_are_counted_but_not_judged():
    """An abstention goes into the abstention rate and never reaches the judge."""
    ask = asker({"question 1": "a1", "question 2": "a2", "question 3": None})
    judge = judger({"a1": Verdict(1.0, True), "a2": Verdict(0.5, False)})
    report = judge_answers([item(1), item(2), item(3)], ask, judge)
    assert len(judge.calls) == 2, f"the abstained answer must not be judged; judge was called {len(judge.calls)} times"
    check(report, "judged", 2)
    check(report, "faithfulness", 0.75)
    check(report, "abstained_when_answerable", 0.333)


def test_unanswerable_items_are_never_judged():
    """Unanswerable items only feed abstained_when_unanswerable, even when the service answered them."""
    ask = asker({"question 1": "a1", "question 2": None, "question 3": "made up"})
    judge = judger({"a1": Verdict(1.0, True), "made up": Verdict(0.0, False)})
    report = judge_answers([item(1), item(2, answerable=False), item(3, answerable=False)], ask, judge)
    assert judge.calls == [("question 1", "a1")], (
        f"only the answerable, answered item is judged; judge was called with {judge.calls!r}"
    )
    check(report, "faithfulness", 1.0)
    check(report, "abstained_when_unanswerable", 0.5)
    check(report, "abstained_when_answerable", 0.0)


def test_a_judge_error_is_counted_and_left_out_of_the_averages():
    """When judge raises ValueError the run continues, judge_errors goes up, and no score is invented."""
    ask = asker({"question 1": "a1", "question 2": "a2", "question 3": "a3"})
    judge = judger({"a1": Verdict(1.0, True), "a2": None, "a3": Verdict(0.5, True)})
    try:
        report = judge_answers([item(1), item(2), item(3)], ask, judge)
    except ValueError:
        raise AssertionError("the judge's ValueError escaped; catch it, count one judge error and carry on")
    check(report, "judge_errors", 1)
    check(report, "judged", 2)
    check(report, "faithfulness", 0.75)
    check(report, "answer_relevance", 1.0)


def test_means_are_none_when_there_is_nothing_to_average():
    """With every judge call failing and no unanswerable items, the empty means are None, not 0."""
    ask = asker({"question 1": "a1"})
    judge = judger({"a1": None})
    report = judge_answers([item(1)], ask, judge)
    check(report, "faithfulness", None)
    check(report, "answer_relevance", None)
    check(report, "judged", 0)
    check(report, "judge_errors", 1)
    check(report, "abstained_when_answerable", 0.0)
    check(report, "abstained_when_unanswerable", None)


def test_means_are_rounded_to_three_places():
    """Two relevant answers out of three is reported as 0.667."""
    ask = asker({"question 1": "a1", "question 2": "a2", "question 3": "a3", "question 4": None})
    judge = judger({"a1": Verdict(1.0, True), "a2": Verdict(1.0, True), "a3": Verdict(0.0, False)})
    report = judge_answers([item(1), item(2), item(3), item(4, answerable=False)], ask, judge)
    check(report, "answer_relevance", 0.667)
    check(report, "faithfulness", 0.667)
    check(report, "abstained_when_unanswerable", 1.0)
