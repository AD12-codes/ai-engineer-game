from challenge import rrf


def close(got, want) -> bool:
    return isinstance(got, (int, float)) and abs(got - want) < 1e-12


def ids(fused) -> list[str]:
    return [item for item, _ in fused]


def test_single_ranking_keeps_its_order():
    """One ranking comes back in the same order, with scores 1/61, 1/62, 1/63."""
    fused = rrf([["x", "y", "z"]])
    assert ids(fused) == ["x", "y", "z"], f"expected ['x', 'y', 'z'], got {ids(fused)!r}"
    want = [1 / 61, 1 / 62, 1 / 63]
    got = [score for _, score in fused]
    assert all(close(g, w) for g, w in zip(got, want)), (
        f"ranks start at 1, so the scores are 1/61, 1/62, 1/63 = {want!r}; got {got!r}"
    )


def test_agreement_beats_a_single_first_place():
    """An id that two lists both rank high beats one that a single list put first."""
    fused = rrf([["a", "b", "c"], ["b", "d", "a"]])
    assert ids(fused) == ["b", "a", "d", "c"], f"expected ['b', 'a', 'd', 'c'], got {ids(fused)!r}"
    assert close(fused[0][1], 1 / 62 + 1 / 61), f"b's score is 1/62 + 1/61 = {1 / 62 + 1 / 61!r}, got {fused[0][1]!r}"
    assert close(fused[1][1], 1 / 61 + 1 / 63), f"a's score is 1/61 + 1/63 = {1 / 61 + 1 / 63!r}, got {fused[1][1]!r}"


def test_every_id_appears_once():
    """The result is the union of the lists: each id once, including ids only one list returned."""
    fused = rrf([["a", "b"], ["c", "a"], ["d"]])
    assert sorted(ids(fused)) == ["a", "b", "c", "d"], f"expected a, b, c and d once each, got {ids(fused)!r}"


def test_ties_are_broken_by_id():
    """Equal scores come out in ascending id order, whatever order the lists arrived in."""
    fused = rrf([["z", "m"], ["q", "b"]])
    assert ids(fused) == ["q", "z", "b", "m"], (
        f"q and z tie at 1/61, b and m tie at 1/62; ties sort by id: expected ['q', 'z', 'b', 'm'], got {ids(fused)!r}"
    )


def test_three_lists():
    """With three lists, the id found in all three wins even though only one list ranked it first."""
    fused = rrf([["x", "y", "z"], ["y", "x", "w"], ["w", "y", "q"]])
    assert ids(fused) == ["y", "x", "w", "q", "z"], f"expected ['y', 'x', 'w', 'q', 'z'], got {ids(fused)!r}"
    want = 1 / 62 + 1 / 61 + 1 / 62
    assert close(fused[0][1], want), f"y's score is 1/62 + 1/61 + 1/62 = {want!r}, got {fused[0][1]!r}"


def test_k_is_a_parameter():
    """A different k changes the scores: with k=0 the top of one list scores 1/1."""
    fused = rrf([["a", "b"], ["b", "c"]], k=0)
    got = dict(fused)
    assert close(got.get("b"), 1 / 2 + 1 / 1), f"with k=0, b scores 1/2 + 1/1 = 1.5, got {got.get('b')!r}"
    assert close(got.get("a"), 1.0), f"with k=0, a scores 1/1 = 1.0, got {got.get('a')!r}"
    assert ids(fused) == ["b", "a", "c"], f"expected ['b', 'a', 'c'], got {ids(fused)!r}"


def test_empty_input():
    """No rankings, or only empty rankings, gives an empty list."""
    assert rrf([]) == [], f"rrf([]) should be [], got {rrf([])!r}"
    assert rrf([[], []]) == [], f"rrf([[], []]) should be [], got {rrf([[], []])!r}"
