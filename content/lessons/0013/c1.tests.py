from challenge import Chunk, GoldenItem, first_relevant_rank, is_relevant, normalise


def chunk(doc_id: str, text: str) -> Chunk:
    return Chunk(chunk_id=f"{doc_id}#0", doc_id=doc_id, title="t", source="s", text=text)


ITEM = GoldenItem(id="q1", question="?", doc_id="kyc", evidence="every two years")


def test_normalise_collapses_whitespace():
    """normalise turns newlines, tabs and double spaces into single spaces and trims the ends."""
    got = normalise("  refreshed every\n two \t  years\n")
    want = "refreshed every two years"
    assert got == want, f"expected {want!r}, got {got!r}"


def test_relevant_when_doc_and_evidence_match():
    """A chunk from the right document that contains the quote is relevant."""
    got = is_relevant(chunk("kyc", "KYC is refreshed every two years for high risk customers."), ITEM)
    assert got is True, f"same doc_id and the quote is in the text, expected True, got {got!r}"


def test_relevant_survives_a_line_break_in_the_chunk():
    """The quote still matches when the chunk text breaks it across lines."""
    got = is_relevant(chunk("kyc", "refreshed every\n two   years for"), ITEM)
    assert got is True, (
        "the chunk says 'every\\n two   years'; after normalising both sides the quote is there, "
        f"expected True, got {got!r}"
    )


def test_evidence_is_normalised_too():
    """Whitespace in the evidence quote itself is collapsed before matching."""
    item = GoldenItem(id="q2", question="?", doc_id="kyc", evidence="every  two\nyears")
    got = is_relevant(chunk("kyc", "refreshed every two years"), item)
    assert got is True, f"normalise the evidence as well as the chunk text; expected True, got {got!r}"


def test_wrong_document_is_not_relevant():
    """The same words in a different document do not count."""
    got = is_relevant(chunk("other", "every two years"), ITEM)
    assert got is False, f"doc_id is 'other', not 'kyc': expected False, got {got!r}"


def test_missing_evidence_is_not_relevant():
    """The right document without the quote does not count."""
    got = is_relevant(chunk("kyc", "every ten years"), ITEM)
    assert got is False, f"the text does not contain the quote: expected False, got {got!r}"


def test_rank_is_one_based_and_first_match_wins():
    """first_relevant_rank counts from 1 and stops at the first relevant result."""
    results = [chunk("x", "no"), chunk("kyc", "every two years"), chunk("kyc", "every two years")]
    got = first_relevant_rank(results, ITEM)
    assert got == 2, f"the first relevant result is the second one, expected 2, got {got!r}"
    top = first_relevant_rank(results[1:], ITEM)
    assert top == 1, f"a relevant top hit is rank 1 (not 0), got {top!r}"


def test_rank_is_none_when_nothing_matches():
    """No relevant result, or no results at all, gives None."""
    got = first_relevant_rank([chunk("x", "no"), chunk("kyc", "every ten years")], ITEM)
    assert got is None, f"nothing is relevant, expected None, got {got!r}"
    empty = first_relevant_rank([], ITEM)
    assert empty is None, f"an empty result list gives None, got {empty!r}"
