from challenge import ABSTAIN, SYSTEM, AskResponse, Chunk, Citation, LLMResult, answer, cited_numbers


def make_chunk(doc_id: str, title: str, text: str) -> Chunk:
    return Chunk(chunk_id=f"{doc_id}#0", doc_id=doc_id, title=title, source=f"https://example.com/{doc_id}", text=text)


TRANSFERS = make_chunk("transfers", "Transfer limits", "The limit for a single mobile transfer is 100000 rupees.")
KYC = make_chunk("kyc", "Customer identity checks", "Identity records are refreshed every two years.")
LOCKERS = make_chunk("lockers", "Safe deposit lockers", "The bank pays 100 times the annual locker rent.")
CHUNKS = [TRANSFERS, KYC, LOCKERS]
QUESTION = "What is the mobile transfer limit?"


class FakeLLM:
    """Stands in for llm.generate. Returns a fixed reply and remembers the prompts."""

    def __init__(self, reply: str):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def __call__(self, system: str, user: str) -> LLMResult:
        self.calls.append((system, user))
        return LLMResult(text=self.reply, input_tokens=len(user) // 4, output_tokens=len(self.reply) // 4)


def abstained_cleanly(response) -> bool:
    return response.abstained is True and response.citations == [] and response.answer == ABSTAIN


def test_cited_numbers_the_lesson_example():
    """cited_numbers("Yes [2]. Also [1][2] and [9].", n_sources=3) is [2, 1]."""
    got = cited_numbers("Yes [2]. Also [1][2] and [9].", n_sources=3)
    assert got == [2, 1], f"expected [2, 1] (valid, unique, in order of first appearance), got {got!r}"


def test_cited_numbers_range_and_form():
    """[0] and numbers above n_sources are dropped; multi-digit numbers work; other bracket forms are not citations."""
    assert cited_numbers("No markers here.", n_sources=5) == [], "no brackets, no citations"
    got = cited_numbers("Zero [0], five [5], six [6].", n_sources=5)
    assert got == [5], f"only 1..5 are valid with n_sources=5, got {got!r}"
    got = cited_numbers("See [12] and [3].", n_sources=12)
    assert got == [12, 3], f"expected [12, 3]; [12] is one citation, not [1] and [2]; got {got!r}"
    got = cited_numbers("See [a], [1, 2], [ 3 ] and 4].", n_sources=5)
    assert got == [], f"only '[' digits ']' counts as a citation, got {got!r}"
    assert all(type(n) is int for n in cited_numbers("[1] [2]", 2)), "return ints, not the matched strings"


def test_answer_with_a_valid_citation():
    """A cited answer is returned stripped, with one Citation built from the cited chunk."""
    llm = FakeLLM("  The limit is 100000 rupees [1].\n")
    got = answer(QUESTION, CHUNKS, llm)
    assert isinstance(got, AskResponse), f"expected an AskResponse, got {type(got).__name__}"
    assert got.answer == "The limit is 100000 rupees [1].", f"expected the model's text, stripped; got {got.answer!r}"
    want = [Citation(chunk_id="transfers#0", title="Transfer limits", source="https://example.com/transfers")]
    assert got.citations == want, f"expected {want!r}, got {got.citations!r}"
    assert got.abstained is False, f"expected abstained False, got {got.abstained!r}"
    assert got.latency_ms == 0, "latency_ms stays 0 here; the caller fills it in"


def test_the_model_gets_system_and_the_numbered_prompt():
    """The model is called once with SYSTEM and the prompt from build_user_prompt, and its token counts are reported."""
    llm = FakeLLM("The limit is 100000 rupees [1].")
    got = answer(QUESTION, CHUNKS, llm)
    assert len(llm.calls) == 1, f"expected exactly one model call, got {len(llm.calls)}"
    system, user = llm.calls[0]
    assert system == SYSTEM, "the first argument to generate must be SYSTEM"
    assert "[1] Transfer limits" in user and user.endswith(f"Question: {QUESTION}"), f"unexpected user prompt: {user!r}"
    assert (got.input_tokens, got.output_tokens) == (len(user) // 4, 7), f"expected the model's token counts, got {(got.input_tokens, got.output_tokens)!r}"


def test_citations_follow_the_order_of_first_appearance():
    """Citing [3] then [1] then [3] again gives the lockers citation, then the transfers one."""
    got = answer(QUESTION, CHUNKS, FakeLLM("Rent is repaid 100 times [3]. The limit is 100000 [1], see also [3] and [8]."))
    ids = [c.chunk_id for c in got.citations]
    assert ids == ["lockers#0", "transfers#0"], f"expected ['lockers#0', 'transfers#0'], got {ids!r}. Source [n] is chunks[n - 1]."
    assert got.abstained is False


def test_abstains_when_the_model_says_so():
    """When the model replies with the abstain sentence, the response is abstained, and the tokens are still counted."""
    got = answer("Who won the cricket world cup?", CHUNKS, FakeLLM(ABSTAIN))
    assert abstained_cleanly(got), f"expected a clean abstain, got {got!r}"
    assert got.input_tokens > 0 and got.output_tokens > 0, "the model was called and paid for: its token counts must be reported"


def test_abstains_when_there_is_no_valid_citation():
    """A fluent answer with no citation, or only one out of range, is replaced by the abstain sentence."""
    for reply in ["The limit is 100000 rupees.", "The limit is 100000 rupees [7]."]:
        got = answer(QUESTION, CHUNKS, FakeLLM(reply))
        assert abstained_cleanly(got), f"reply {reply!r} has no valid citation, expected a clean abstain, got {got!r}"
        assert got.input_tokens > 0, "the model was called, so input_tokens is not 0"


def test_abstain_sentence_wins_over_a_citation():
    """Text that contains the abstain sentence is an abstention even if it also cites a source."""
    got = answer(QUESTION, CHUNKS, FakeLLM(f"{ABSTAIN} Source [2] mentions identity records."))
    assert abstained_cleanly(got), f"the abstain sentence is in the text, so citations must be empty and answer == ABSTAIN; got {got!r}"


def test_no_chunks_means_no_model_call():
    """With no chunks the model is not called at all, and both token counts are 0."""
    llm = FakeLLM("The limit is 100000 rupees [1].")
    got = answer("anything", [], llm)
    assert llm.calls == [], f"no chunks, no model call, no cost; but generate was called {len(llm.calls)} time(s)"
    assert abstained_cleanly(got), f"expected a clean abstain, got {got!r}"
    assert (got.input_tokens, got.output_tokens) == (0, 0), f"expected token counts (0, 0), got {(got.input_tokens, got.output_tokens)!r}"
