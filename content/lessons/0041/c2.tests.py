from challenge import evaluate, first_relevant_rank, mrr, recall_at_k, rrf

GOLDEN = [
    {"id": "q001", "dense": ["c1", "c2", "c3", "c4", "c5", "c6"], "lexical": ["c9", "c1", "c7"], "relevant": {"c1"}},
    {"id": "q002", "dense": ["c4", "c8", "c2", "c5", "c1", "c7"], "lexical": ["c7", "c2", "c3"], "relevant": {"c7"}},
    {"id": "q003", "dense": ["c3", "c1", "c2"], "lexical": ["c6", "c5", "c4"], "relevant": {"c9"}},
    {"id": "q004", "dense": ["c5", "c6", "c2", "c8"], "lexical": ["c2", "c5", "c1"], "relevant": {"c2", "c3"}},
]


def close(a, b):
    return abs(a - b) < 1e-9


def test_rrf_score_is_one_over_k_plus_rank():
    """An id ranked 1st in one list and 3rd in the other scores 1/61 + 1/63 with k = 60."""
    fused = dict(rrf([["a", "b", "c"], ["b", "d", "a"]]))
    assert close(fused["a"], 1 / 61 + 1 / 63), f"a is 1st and 3rd: expected {1 / 61 + 1 / 63}, got {fused['a']}. Ranks start at 1."
    assert close(fused["d"], 1 / 62), f"d appears in one list at rank 2: expected {1 / 62}, got {fused['d']}"


def test_rrf_rewards_agreement():
    """An id that both lists rank well beats an id that only one list ranks first; the order is best first."""
    fused = rrf([["a", "b", "c"], ["b", "d", "a"]])
    assert [item for item, _ in fused] == ["b", "a", "d", "c"], f"expected b, a, d, c; got {[item for item, _ in fused]}"


def test_rrf_breaks_ties_by_id_and_takes_k():
    """Equal scores come out in id order, and a different k changes the scores."""
    fused = rrf([["y"], ["x"]])
    assert [item for item, _ in fused] == ["x", "y"], f"x and y tie at 1/61, so id order decides; got {fused!r}"
    fused = dict(rrf([["a", "b"]], k=1))
    assert close(fused["a"], 1 / 2) and close(fused["b"], 1 / 3), f"with k=1 the scores are 1/2 and 1/3, got {fused!r}"


def test_first_relevant_rank_is_one_based():
    """The first relevant id's position counts from 1, and no relevant id gives None."""
    assert first_relevant_rank(["c4", "c7", "c2"], {"c7"}) == 2
    assert first_relevant_rank(["c4", "c7", "c2"], {"c2", "c7"}) == 2, "with two relevant ids, the first one found counts"
    assert first_relevant_rank(["c4", "c7", "c2"], {"c9"}) is None, "nothing relevant was retrieved: return None"
    assert first_relevant_rank([], {"c1"}) is None


def test_recall_and_mrr_by_hand():
    """Ranks 1, 2 and a miss give recall@5 of 2/3 and an MRR of 0.5; a miss counts in the denominator."""
    ranks = [1, 2, None]
    assert close(recall_at_k(ranks, 5), 2 / 3), f"two of three questions were found: expected 0.667, got {recall_at_k(ranks, 5)}"
    assert close(mrr(ranks), 0.5), f"(1/1 + 1/2 + 0) / 3 is 0.5, got {mrr(ranks)}. Divide by all questions, not only the hits."


def test_recall_respects_k_and_mrr_does_not():
    """A hit at rank 6 is outside recall@5 but still adds 1/6 to MRR."""
    ranks = [1, 6, None, 3]
    assert close(recall_at_k(ranks, 5), 0.5), f"ranks 1 and 3 are within 5: expected 0.5, got {recall_at_k(ranks, 5)}"
    assert close(recall_at_k(ranks, 1), 0.25), f"only rank 1 is within 1: expected 0.25, got {recall_at_k(ranks, 1)}"
    assert close(mrr(ranks), 0.375), f"(1 + 1/6 + 0 + 1/3) / 4 is 0.375, got {mrr(ranks)}"


def test_evaluate_vector_mode():
    """Vector mode scores the dense ranking alone: recall@5 0.5, MRR 0.375, and q002 and q003 missed."""
    got = evaluate(GOLDEN, "vector")
    assert got["n"] == 4, f"n should be 4, got {got['n']!r}"
    assert close(got["recall"], 0.5), f"expected recall 0.5, got {got['recall']}"
    assert close(got["mrr"], 0.375), f"expected MRR 0.375, got {got['mrr']}"
    assert got["misses"] == ["q002", "q003"], f"q002 is found only at rank 6 and q003 not at all; got {got['misses']!r}"


def test_evaluate_hybrid_mode():
    """Hybrid mode fuses dense and lexical with RRF first: recall@5 0.75, MRR 0.5, and only q003 missed."""
    got = evaluate(GOLDEN, "hybrid")
    assert close(got["recall"], 0.75), f"BM25 lifts q002's evidence into the top five: expected 0.75, got {got['recall']}"
    assert close(got["mrr"], 0.5), f"fused ranks are 1, 2, miss, 2: expected 0.5, got {got['mrr']}"
    assert got["misses"] == ["q003"], f"expected only q003 to be missed, got {got['misses']!r}"


def test_evaluate_uses_k():
    """A smaller k changes recall and the misses, and leaves MRR alone."""
    got = evaluate(GOLDEN, "hybrid", k=1)
    assert close(got["recall"], 0.25), f"only q001 has its evidence at rank 1: expected 0.25, got {got['recall']}"
    assert close(got["mrr"], 0.5), f"MRR does not depend on k: expected 0.5, got {got['mrr']}"
    assert got["misses"] == ["q002", "q003", "q004"], f"got {got['misses']!r}"
