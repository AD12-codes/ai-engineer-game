from challenge import ABSTAIN, Verdict, apply_guard, read_verdict


def grounding(score, action="NONE", relevance=0.9):
    return {"contextualGroundingPolicy": {"filters": [
        {"type": "GROUNDING", "threshold": 0.7, "score": score, "action": action},
        {"type": "RELEVANCE", "threshold": 0.5, "score": relevance, "action": "NONE"},
    ]}}


def pii(*entities):
    return {"sensitiveInformationPolicy": {"piiEntities": [
        {"match": "x", "type": kind, "action": action} for kind, action in entities
    ]}}


def answered():
    return {"answer": "The limit is 100000 rupees [1].", "citations": [{"chunk_id": "transfers#0"}], "abstained": False}


class Guard:
    def __init__(self, verdict):
        self.verdict, self.calls = verdict, []

    def __call__(self, question, sources, answer):
        self.calls.append((question, sources, answer))
        return self.verdict


def test_a_supported_answer_passes_unchanged():
    """Action NONE: the text is the answer you passed in, with both scores read."""
    response = {"action": "NONE", "outputs": [], "assessments": [grounding(0.93)]}
    got = read_verdict("The limit is 100000 rupees.", response)
    want = Verdict(False, "The limit is 100000 rupees.", 0.93, 0.9, [])
    assert got == want, f"expected {want!r}, got {got!r}"


def test_a_blocked_grounding_filter_blocks():
    """A GROUNDING filter with action BLOCKED gives blocked=True and the guardrail's own text."""
    response = {"action": "GUARDRAIL_INTERVENED", "outputs": [{"text": ABSTAIN}], "assessments": [grounding(0.12, "BLOCKED")]}
    got = read_verdict("The limit is 900000 rupees.", response)
    assert got.blocked is True, f"expected blocked=True, got {got.blocked!r}"
    assert got.text == ABSTAIN and got.grounding == 0.12, f"expected the output text and score 0.12, got {got!r}"


def test_masking_is_an_intervention_but_not_a_block():
    """An ANONYMIZED email changes the text and fills masked, and blocked stays False."""
    response = {
        "action": "GUARDRAIL_INTERVENED",
        "outputs": [{"text": ""}, {"text": ""}, {"text": "Write to {EMAIL} or {PHONE}."}],
        "assessments": [{**grounding(0.88), **pii(("EMAIL", "ANONYMIZED"), ("PHONE", "ANONYMIZED"))}],
    }
    got = read_verdict("Write to help@example.com or 555 0100.", response)
    assert got.blocked is False, "masking must not count as blocked; work blocked out from the individual actions"
    assert got.text == "Write to {EMAIL} or {PHONE}.", (
        f"expected the masked text, which is the last output (the first two belong to the source and the question), got {got.text!r}"
    )
    assert got.masked == ["EMAIL", "PHONE"], f"expected ['EMAIL', 'PHONE'], got {got.masked!r}"


def test_missing_policies_and_several_assessments():
    """Assessments may lack either policy; scores are None when absent, and a blocked entity blocks."""
    empty = read_verdict("ok", {"action": "NONE", "outputs": [], "assessments": []})
    assert empty == Verdict(False, "ok", None, None, []), f"no assessments should give no scores, got {empty!r}"
    response = {
        "action": "GUARDRAIL_INTERVENED", "outputs": [],
        "assessments": [{}, pii(("PASSWORD", "BLOCKED")), {"contextualGroundingPolicy": {}}],
    }
    got = read_verdict("the password is hunter2", response)
    assert got.blocked is True and got.masked == [], f"a BLOCKED entity blocks and is not 'masked', got {got!r}"
    assert got.text == "the password is hunter2", f"with no outputs the text falls back to the answer, got {got.text!r}"
    assert got.grounding is None, f"expected grounding None, got {got.grounding!r}"


def test_no_guard_or_already_abstained_changes_nothing():
    """With guard None, or an abstained response, the response is returned as it is and the guard is not called."""
    response = answered()
    assert apply_guard(response, "q", ["s"], None) == answered(), "guard=None must leave the response alone"
    guard = Guard(Verdict(False, "x", 1.0, 1.0, []))
    abstained = {"answer": ABSTAIN, "citations": [], "abstained": True}
    got = apply_guard(abstained, "q", ["s"], guard)
    assert guard.calls == [], f"the guard was called {len(guard.calls)} time(s) for an abstention; that is a paid call for nothing"
    assert got == {"answer": ABSTAIN, "citations": [], "abstained": True}, f"an abstention must come back unchanged, got {got!r}"


def test_a_block_turns_the_answer_into_an_abstention():
    """A blocked verdict replaces the answer, clears the citations, sets abstained, and records the score."""
    guard = Guard(Verdict(True, ABSTAIN, 0.2, 0.9, []))
    got = apply_guard(answered(), "What is the limit?", ["Source."], guard)
    want = {"answer": ABSTAIN, "citations": [], "abstained": True, "grounding": 0.2}
    assert got == want, f"expected {want!r}, got {got!r}"
    assert guard.calls == [("What is the limit?", ["Source."], "The limit is 100000 rupees [1].")], f"the guard should get question, sources, answer once; got {guard.calls!r}"


def test_a_masked_answer_keeps_its_citations():
    """A verdict that is not blocked replaces only the text; citations and abstained stay."""
    guard = Guard(Verdict(False, "Write to {EMAIL} [1].", 0.9, 0.9, ["EMAIL"]))
    got = apply_guard(answered(), "q", ["s"], guard)
    assert got["answer"] == "Write to {EMAIL} [1].", f"expected the masked text, got {got['answer']!r}"
    assert got["abstained"] is False and len(got["citations"]) == 1, f"citations and abstained must stay, got {got!r}"
    assert got["grounding"] == 0.9, f"expected grounding 0.9, got {got.get('grounding')!r}"
