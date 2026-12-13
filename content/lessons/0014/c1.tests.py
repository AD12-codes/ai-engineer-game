import math

from challenge import BM25Index, Chunk, tokenize


def close(got, want) -> bool:
    return isinstance(got, (int, float)) and abs(got - want) < 1e-9


def chunk(n: int, text: str) -> Chunk:
    return Chunk(chunk_id=f"d#{n}", doc_id="d", title="t", source="s", text=text)


def bank_index() -> BM25Index:
    return BM25Index([
        chunk(0, "the bank and the customer"),
        chunk(1, "the bank and the ombudsman"),
        chunk(2, "the bank and the branch"),
    ])


def test_tokenize_lowercases_and_splits_on_punctuation():
    """tokenize lower-cases and keeps only runs of letters and digits."""
    got = tokenize("Form A2, para 4(b)!")
    want = ["form", "a2", "para", "4", "b"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_idf_is_large_for_rare_terms():
    """idf follows log(1 + (N - n + 0.5) / (n + 0.5)): rare terms score high, common ones near zero."""
    index = bank_index()
    rare, common = index.idf("ombudsman"), index.idf("bank")
    assert close(rare, math.log(1 + 2.5 / 1.5)), f"'ombudsman' is in 1 of 3 chunks: expected {math.log(1 + 2.5 / 1.5):.6f}, got {rare!r}"
    assert close(common, math.log(1 + 0.5 / 3.5)), f"'bank' is in 3 of 3 chunks: expected {math.log(1 + 0.5 / 3.5):.6f}, got {common!r}"


def test_idf_of_an_unknown_term():
    """A term in no chunk has n = 0, which gives log(1 + (N + 0.5) / 0.5) and no error."""
    got = bank_index().idf("zebra")
    assert close(got, math.log(8)), f"with N = 3 and n = 0 the idf is log(8) = {math.log(8):.6f}, got {got!r}"


def test_score_of_one_term_in_an_average_length_chunk():
    """One occurrence in a chunk of average length scores exactly idf(term)."""
    index = bank_index()
    got = index.score(["ombudsman"], 1)
    want = math.log(1 + 2.5 / 1.5)
    assert close(got, want), f"tf = 1 and length = average makes the fraction 1, so the score is the idf {want:.6f}; got {got!r}"
    zero = index.score(["ombudsman"], 0)
    assert close(zero, 0.0), f"chunk 0 does not contain the term, expected 0.0, got {zero!r}"


def test_score_adds_up_over_query_terms():
    """The score of a two-term query is the sum of the two single-term scores."""
    index = bank_index()
    got = index.score(["bank", "ombudsman"], 1)
    want = math.log(1 + 0.5 / 3.5) + math.log(1 + 2.5 / 1.5)
    assert close(got, want), f"expected idf(bank) + idf(ombudsman) = {want:.6f}, got {got!r}"


def test_repeats_count_less_each_time():
    """With equal lengths, tf 1, 2 and 3 score idf times 1, 5/3.5 and 7.5/4.5: growing, but levelling off."""
    index = BM25Index([
        chunk(0, "loan fee fee"),
        chunk(1, "loan loan fee"),
        chunk(2, "loan loan loan"),
        chunk(3, "rent rent rent"),
    ])
    idf = math.log(1 + 1.5 / 3.5)
    got = [index.score(["loan"], i) for i in range(4)]
    want = [idf, idf * 5 / 3.5, idf * 7.5 / 4.5, 0.0]
    for i in range(4):
        assert close(got[i], want[i]), f"chunk {i}: expected {want[i]:.6f}, got {got[i]!r} (k1 = 1.5, every chunk has 3 tokens)"


def test_long_chunks_are_scaled_down_by_b():
    """The same single occurrence scores lower in a longer chunk, and b = 0 switches that off."""
    chunks = [
        chunk(0, "gold loan"),
        chunk(1, "gold loan and many other words about lockers"),
        chunk(2, "nothing here at all today"),
    ]
    index = BM25Index(chunks)
    idf = math.log(1 + 1.5 / 2.5)
    short, long = index.score(["gold"], 0), index.score(["gold"], 1)
    want_short = idf * 2.5 / (1 + 1.5 * (0.25 + 0.75 * 2 / 5))
    want_long = idf * 2.5 / (1 + 1.5 * (0.25 + 0.75 * 8 / 5))
    assert close(short, want_short), f"2-token chunk (average is 5): expected {want_short:.6f}, got {short!r}"
    assert close(long, want_long), f"8-token chunk (average is 5): expected {want_long:.6f}, got {long!r}"
    flat = BM25Index(chunks, b=0.0)
    a, c = flat.score(["gold"], 0), flat.score(["gold"], 1)
    assert close(a, idf) and close(c, idf), f"with b = 0 length is ignored and both score the idf {idf:.6f}; got {a!r} and {c!r}"


def test_search_ranks_the_rare_term_first():
    """search('bank ombudsman') puts the only chunk with 'ombudsman' first and returns (chunk, score) pairs."""
    index = bank_index()
    results = index.search("bank ombudsman", k=3)
    ids = [c.chunk_id for c, _ in results]
    assert ids == ["d#1", "d#0", "d#2"], f"expected d#1 first, then the tie d#0, d#2 in index order; got {ids!r}"
    want = math.log(1 + 0.5 / 3.5) + math.log(1 + 2.5 / 1.5)
    assert close(results[0][1], want), f"top score should be {want:.6f}, got {results[0][1]!r}"


def test_search_drops_zero_scores_and_cuts_at_k():
    """Chunks that match no query term are left out, and at most k results come back."""
    index = BM25Index([
        chunk(0, "alpha beta"),
        chunk(1, "gamma delta"),
        chunk(2, "beta alpha"),
        chunk(3, "alpha alpha"),
    ])
    ids = [c.chunk_id for c, _ in index.search("alpha", k=5)]
    assert ids == ["d#3", "d#0", "d#2"], f"d#1 has no 'alpha' and must not appear; ties keep index order. Got {ids!r}"
    top = [c.chunk_id for c, _ in index.search("ALPHA, beta!", k=1)]
    assert top == ["d#0"], f"the query is tokenised too, and k=1 keeps one result; got {top!r}"
    none = index.search("zeta", k=5)
    assert none == [], f"no chunk contains the term: expected [], got {none!r}"
    empty = BM25Index([]).search("alpha", k=5)
    assert empty == [], f"an empty index returns [], got {empty!r}"
