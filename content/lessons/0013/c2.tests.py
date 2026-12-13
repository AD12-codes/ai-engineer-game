from challenge import Chunk, GoldenItem, evaluate, mrr, recall_at_k


def close(got, want) -> bool:
    return isinstance(got, (int, float)) and abs(got - want) < 1e-9


def chunk(doc_id: str, text: str) -> Chunk:
    return Chunk(chunk_id=f"{doc_id}#0", doc_id=doc_id, title="t", source="s", text=text)


# A tiny corpus and a fake search: each question maps to a fixed result list.
KYC = chunk("kyc", "Records are refreshed every two years for high risk customers.")
TRANSFERS = chunk("transfers", "The limit is 100000 rupees for one mobile transfer.")
LOCKERS = chunk("lockers", "The bank pays 100 times the annual locker rent.")
FILLER = chunk("filler", "Nothing useful here.")

RESULTS = {
    "kyc?": [KYC, FILLER, TRANSFERS],                 # rank 1
    "transfers?": [FILLER, LOCKERS, TRANSFERS],       # rank 3
    "lockers?": [FILLER, KYC, TRANSFERS],             # not found
    "ceo?": [FILLER],                                 # unanswerable
}

ITEMS = [
    GoldenItem(id="q1", question="kyc?", doc_id="kyc", evidence="every two years"),
    GoldenItem(id="q2", question="transfers?", doc_id="transfers", evidence="100000 rupees"),
    GoldenItem(id="q3", question="lockers?", doc_id="lockers", evidence="100 times the annual locker rent"),
    GoldenItem(id="q4", question="ceo?", doc_id="", evidence="", answerable=False),
]


def test_recall_counts_ranks_within_k():
    """recall_at_k([1, 3, None, 8], 5) is 0.5: two of the four ranks are 5 or better."""
    got = recall_at_k([1, 3, None, 8], 5)
    assert close(got, 0.5), f"expected 0.5, got {got!r}"


def test_recall_boundary_is_inclusive():
    """A rank equal to k is a hit; a rank of k + 1 is not."""
    got = recall_at_k([5, 6], 5)
    assert close(got, 0.5), f"rank 5 is inside the top 5 and rank 6 is not: expected 0.5, got {got!r}"
    one = recall_at_k([1, 2, 3], 1)
    assert close(one, 1 / 3), f"recall@1 of [1, 2, 3] is 1/3, got {one!r}"


def test_mrr_by_hand():
    """mrr([1, 3, None, 8]) is (1 + 1/3 + 0 + 1/8) / 4."""
    got = mrr([1, 3, None, 8])
    want = (1 + 1 / 3 + 0 + 1 / 8) / 4
    assert close(got, want), f"expected {want:.6f}, got {got!r}"


def test_mrr_keeps_misses_in_the_denominator():
    """A miss adds 0 to the sum but still counts as a question."""
    got = mrr([1, None])
    assert close(got, 0.5), (
        f"one top hit and one miss is (1 + 0) / 2 = 0.5, got {got!r}. "
        "Dividing by the hits only gives 1.0, which flatters the retriever."
    )
    zero = mrr([None, None])
    assert close(zero, 0.0), f"all misses gives 0.0, got {zero!r}"


def test_evaluate_reports_the_four_keys():
    """evaluate returns n, recall@5, mrr and misses for the answerable items."""
    report = evaluate(ITEMS, lambda q: RESULTS[q])
    assert isinstance(report, dict), f"expected a dict, got {type(report).__name__}"
    assert set(report) == {"n", "recall@5", "mrr", "misses"}, f"unexpected keys: {sorted(report)}"
    assert report["n"] == 3, f"three items are answerable, n was {report['n']!r}"
    assert close(report["recall@5"], 2 / 3), f"ranks are [1, 3, None]: recall@5 is 2/3, got {report['recall@5']!r}"
    want = (1 + 1 / 3) / 3
    assert close(report["mrr"], want), f"mrr should be {want:.6f}, got {report['mrr']!r}"
    assert report["misses"] == ["q3"], f"only q3 was not found, misses was {report['misses']!r}"


def test_evaluate_never_searches_unanswerable_items():
    """Items with answerable=False are skipped: no search call, not counted in n."""
    asked = []

    def search(question):
        asked.append(question)
        return RESULTS[question]

    report = evaluate(ITEMS, search)
    assert asked == ["kyc?", "transfers?", "lockers?"], (
        f"search should run once per answerable question, in order; it was called with {asked!r}"
    )
    assert report["n"] == 3, f"n counts answerable items only, got {report['n']!r}"


def test_evaluate_uses_k_for_the_key_and_the_misses():
    """With k=1 the key is recall@1 and a rank-3 hit is listed as a miss."""
    report = evaluate(ITEMS, lambda q: RESULTS[q], k=1)
    assert "recall@1" in report, f"the key is built from k; got keys {sorted(report)}"
    assert close(report["recall@1"], 1 / 3), f"only q1 is at rank 1: expected 1/3, got {report['recall@1']!r}"
    assert report["misses"] == ["q2", "q3"], (
        f"q2 was found at rank 3, outside the top 1, so it is a miss too; got {report['misses']!r}"
    )
    want = (1 + 1 / 3) / 3
    assert close(report["mrr"], want), f"mrr does not depend on k: expected {want:.6f}, got {report['mrr']!r}"
