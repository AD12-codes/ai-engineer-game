from challenge import SYSTEM, AskResponse, Chunk, FakeLLM, LLMResult, Pipeline, build_user_prompt

TRANSFERS = Chunk(
    chunk_id="transfers#0", doc_id="transfers", title="Transfer limits",
    source="https://example.com/transfers", text="The limit for a single mobile transfer is 100000 rupees.",
)
KYC = Chunk(
    chunk_id="kyc#0", doc_id="kyc", title="Customer identity checks",
    source="https://example.com/kyc", text="Staff must verify the identity of every customer.",
)
LOCKERS = Chunk(
    chunk_id="lockers#0", doc_id="lockers", title="Safe deposit lockers",
    source="https://example.com/lockers", text="The bank pays 100 times the annual locker rent.",
)
REPLY = "A single mobile transfer is limited to 100000 rupees [1]."
QUESTION = "What is the mobile transfer limit?"


def test_prompt_for_one_chunk():
    """One chunk gives: Sources, blank line, [1] title, text, blank line, Question."""
    got = build_user_prompt(QUESTION, [TRANSFERS])
    want = (
        "Sources:\n\n"
        "[1] Transfer limits\n"
        "The limit for a single mobile transfer is 100000 rupees.\n\n"
        "Question: What is the mobile transfer limit?"
    )
    assert got == want, f"expected {want!r}, got {got!r}"


def test_prompt_numbers_chunks_from_one_with_blank_lines_between():
    """Chunks are numbered [1], [2], [3] in the order given and separated by one blank line."""
    got = build_user_prompt("Q?", [TRANSFERS, KYC, LOCKERS])
    want = (
        "Sources:\n\n"
        "[1] Transfer limits\nThe limit for a single mobile transfer is 100000 rupees.\n\n"
        "[2] Customer identity checks\nStaff must verify the identity of every customer.\n\n"
        "[3] Safe deposit lockers\nThe bank pays 100 times the annual locker rent.\n\n"
        "Question: Q?"
    )
    assert "[0]" not in got, "sources are numbered from 1, not 0: use enumerate(chunks, start=1)"
    assert got == want, f"expected {want!r}, got {got!r}"


def test_fake_llm_is_callable_and_returns_the_reply():
    """A FakeLLM object is called like a function and returns its fixed reply with len // 4 token counts."""
    fake = FakeLLM("Hello there.")
    assert callable(fake), "FakeLLM needs a __call__ method so the object can be called like generate"
    got = fake("system text", "x" * 41)
    want = LLMResult(text="Hello there.", input_tokens=10, output_tokens=3)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_fake_llm_remembers_every_call():
    """Each call appends (system, user) to calls, and two fakes do not share a list."""
    fake, other = FakeLLM("a"), FakeLLM("b")
    assert fake.calls == [], f"calls should start empty, got {fake.calls!r}"
    fake("s1", "u1")
    fake("s2", "u2")
    assert fake.calls == [("s1", "u1"), ("s2", "u2")], f"got {fake.calls!r}"
    assert other.calls == [], "each FakeLLM must have its own calls list: create it in __init__"


def make_pipeline(chunks, reply=REPLY):
    seen: list[tuple[str, int]] = []

    def fake_search(question: str, k: int) -> list[Chunk]:
        seen.append((question, k))
        return chunks[:k]

    return Pipeline(search=fake_search, generate=FakeLLM(reply)), seen


def test_ask_returns_the_answer_and_token_counts():
    """ask returns an AskResponse with the model's text, its token counts and the three placeholders."""
    pipeline, _ = make_pipeline([TRANSFERS, KYC])
    got = pipeline.ask(QUESTION)
    assert isinstance(got, AskResponse), f"expected an AskResponse, got {type(got).__name__}"
    user = build_user_prompt(QUESTION, [TRANSFERS, KYC])
    want = AskResponse(
        answer=REPLY, citations=[], abstained=False, latency_ms=0,
        input_tokens=len(user) // 4, output_tokens=len(REPLY) // 4,
    )
    assert got == want, f"expected {want!r}, got {got!r}"


def test_ask_sends_system_and_the_built_prompt_to_the_model():
    """The model is called once, with SYSTEM and the user prompt built from the retrieved chunks."""
    pipeline, _ = make_pipeline([TRANSFERS, KYC, LOCKERS])
    pipeline.ask(QUESTION, k=2)
    calls = pipeline.generate.calls
    assert len(calls) == 1, f"expected one model call, got {len(calls)}"
    system, user = calls[0]
    assert system == SYSTEM, f"the first argument must be SYSTEM, got {system!r}"
    assert user.startswith("Sources:\n\n[1] Transfer limits\n"), f"prompt starts wrongly: {user[:60]!r}"
    assert "\n\n[2] " in user, "the second source is missing from the prompt"
    assert "[3]" not in user, "k=2 was asked for, so only two sources belong in the prompt"
    assert user.endswith("Question: What is the mobile transfer limit?"), f"prompt ends wrongly: {user[-60:]!r}"


def test_ask_passes_question_and_k_to_search():
    """ask calls self.search with the question and k, and k defaults to 5."""
    pipeline, seen = make_pipeline([TRANSFERS, KYC, LOCKERS])
    pipeline.ask(QUESTION)
    pipeline.ask("Another?", k=1)
    assert seen == [(QUESTION, 5), ("Another?", 1)], f"expected search calls [(question, 5), ('Another?', 1)], got {seen!r}"
