from challenge import SearchResult, rerank_results


def result(n: int, text: str, score: float = 0.03) -> SearchResult:
    return SearchResult(chunk_id=f"d#{n}", doc_id="d", title="t", source="s", text=text, score=score)


def fake_rerank(query: str, documents: list[str]) -> list[float]:
    """Scores a document by how many of the query's words it contains."""
    words = set(query.lower().split())
    return [float(len(words & set(doc.lower().split()))) for doc in documents]


def fixed(scores: list[float]):
    """A reranker that returns these scores, whatever it is asked."""
    return lambda query, documents: list(scores[: len(documents)])


def ids(results) -> list[str]:
    return [r.chunk_id for r in results]


POOL = [
    result(0, "lockers are rented yearly"),
    result(1, "escalate to the ombudsman after 30 days"),
    result(2, "gold loan value"),
]


def test_sorts_by_reranker_score_highest_first():
    """The result the reranker scores highest comes first, whatever its fused position was."""
    got = rerank_results("when can I go to the ombudsman", POOL, fake_rerank)
    assert isinstance(got, list), f"expected a list, got {type(got).__name__}"
    assert ids(got)[:1] == ["d#1"], f"the ombudsman chunk shares the most words with the query; expected d#1 first, got {ids(got)!r}"
    assert len(got) == 3, f"three results in, k=5: expected all three back, got {len(got)}"


def test_results_carry_the_reranker_score():
    """Each returned result has the reranker's score in score, replacing the fused one."""
    got = rerank_results("q", POOL, fixed([0.1, 7.5, -2.0]), k=2)
    assert ids(got) == ["d#1", "d#0"], f"scores 0.1, 7.5, -2.0 with k=2: expected ['d#1', 'd#0'], got {ids(got)!r}"
    scores = [r.score for r in got]
    assert scores == [7.5, 0.1], f"expected the reranker scores [7.5, 0.1] on the results, got {scores!r}"


def test_input_results_are_not_changed():
    """The results passed in keep their order and their old scores: the function returns copies."""
    pool = [result(0, "a", 0.031), result(1, "b", 0.030), result(2, "c", 0.029)]
    got = rerank_results("q", pool, fixed([1.0, 3.0, 2.0]))
    assert ids(pool) == ["d#0", "d#1", "d#2"], f"the caller's list was re-ordered: {ids(pool)!r}"
    old = [r.score for r in pool]
    assert old == [0.031, 0.030, 0.029], f"the caller's objects were modified; their scores are now {old!r}. Return copies."
    assert ids(got) == ["d#1", "d#2", "d#0"], f"expected ['d#1', 'd#2', 'd#0'], got {ids(got)!r}"


def test_reranker_is_called_once_with_the_pool_texts():
    """rerank is called exactly once, with the query and the texts of the pool in order."""
    calls = []

    def spy(query, documents):
        calls.append((query, list(documents)))
        return [0.0] * len(documents)

    rerank_results("ombudsman", POOL, spy)
    assert len(calls) == 1, f"one model call per query, not one per document: rerank was called {len(calls)} times"
    query, documents = calls[0]
    assert query == "ombudsman", f"the query should be passed through unchanged, got {query!r}"
    want = [r.text for r in POOL]
    assert documents == want, f"expected the pool's texts in order {want!r}, got {documents!r}"


def test_only_the_first_candidates_are_scored():
    """Results beyond `candidates` never reach the reranker and are never returned."""
    seen = []

    def spy(query, documents):
        seen.extend(documents)
        return fake_rerank(query, documents)

    results = [result(0, "alpha"), result(1, "beta"), result(2, "ombudsman ombudsman"), result(3, "ombudsman")]
    got = rerank_results("ombudsman", results, spy, candidates=2, k=5)
    assert seen == ["alpha", "beta"], f"with candidates=2 only the first two texts are scored, the reranker saw {seen!r}"
    assert ids(got) == ["d#0", "d#1"], f"d#2 and d#3 are outside the pool and cannot come back; got {ids(got)!r}"


def test_equal_scores_keep_their_original_order():
    """A tie does not crash and leaves the tied results in fused order."""
    pool = [result(0, "x"), result(1, "x"), result(2, "x"), result(3, "x")]
    try:
        got = rerank_results("q", pool, fixed([2.0, 5.0, 2.0, 5.0]))
    except TypeError as error:
        raise AssertionError(
            f"sorting crashed on a tie: {error}. Sort with key= so that only the score is compared, never the results."
        )
    assert ids(got) == ["d#1", "d#3", "d#0", "d#2"], (
        f"scores 2, 5, 2, 5: the 5s first in their original order, then the 2s: expected ['d#1', 'd#3', 'd#0', 'd#2'], got {ids(got)!r}"
    )


def test_negative_scores_and_small_pools():
    """Raw model scores can all be negative; the least negative wins, and k larger than the pool returns the pool."""
    pool = [result(0, "a"), result(1, "b"), result(2, "c")]
    got = rerank_results("q", pool, fixed([-4.0, -11.2, -0.5]), k=10)
    assert ids(got) == ["d#2", "d#0", "d#1"], f"-0.5 is the highest of -4.0, -11.2, -0.5: expected ['d#2', 'd#0', 'd#1'], got {ids(got)!r}"
    one = rerank_results("q", pool, fixed([-4.0, -11.2, -0.5]), k=1)
    assert ids(one) == ["d#2"], f"k=1 keeps only the best, got {ids(one)!r}"
    empty = rerank_results("q", [], lambda q, d: [], k=5)
    assert empty == [], f"no results in gives [], got {empty!r}"
