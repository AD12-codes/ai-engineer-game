import math

from challenge import DIM, Pipeline, Store, _bucket, batched, fake_embed

# The lesson's made-up handbook for a made-up bank.
TOY_DOCS = [
    ("kyc", "Staff must verify the identity of every customer before opening an account. "
            "Identity records are refreshed every two years for high risk customers and every ten years for low risk customers."),
    ("transfers", "The limit for a single mobile transfer is 100000 rupees. "
                  "Transfers to hospitals and schools have a higher limit of 500000 rupees."),
    ("complaints", "A customer who receives no reply within 30 days may escalate the complaint to the ombudsman. "
                   "The ombudsman does not charge a fee."),
    ("gold-loans", "A loan against gold jewellery must not exceed 75 per cent of the value of the gold. "
                   "The value is the average closing price over the preceding 30 days."),
    ("lockers", "If locker contents are lost through staff fraud, the bank pays the customer 100 times the annual locker rent."),
    ("form-a2", "Form A2 must be filed for every outward remittance. Circular NB-2041 removed the paper copy requirement."),
]
TOY_CHUNKS = [{"chunk_id": f"{doc_id}#0", "text": text} for doc_id, text in TOY_DOCS]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def test_bucket_is_stable_and_in_range():
    """_bucket gives the same known number on every run and every machine."""
    got = [_bucket("ombudsman"), _bucket("rupees"), _bucket("bank"), _bucket("banks")]
    assert got == [229, 242, 170, 293], f"expected [229, 242, 170, 293], got {got!r}. Use sha256, the first 4 bytes, big-endian, modulo 384 (not the built-in hash)."


def test_one_vector_of_384_floats_per_text():
    """fake_embed returns one list of DIM floats for each input text."""
    got = fake_embed(["first text", "second", "third one here"])
    assert len(got) == 3, f"expected 3 vectors for 3 texts, got {len(got)}"
    assert all(len(v) == DIM for v in got), f"every vector needs {DIM} numbers, got lengths {[len(v) for v in got]}"


def test_tokens_are_lower_cased_words_counted_into_buckets():
    """"Ombudsman, OMBUDSMAN!" puts everything in bucket 229, which is 1.0 after normalising."""
    (vector,) = fake_embed(["Ombudsman, OMBUDSMAN!"])
    nonzero = {i: x for i, x in enumerate(vector) if x != 0.0}
    assert list(nonzero) == [229], f"expected only bucket 229 to be non-zero, got buckets {list(nonzero)!r}"
    assert abs(nonzero[229] - 1.0) < 1e-9, f"two hits in one bucket normalise to 1.0, got {nonzero[229]}"


def test_vectors_have_length_one():
    """Every vector of a non-empty text has length 1."""
    for vector in fake_embed([text for _, text in TOY_DOCS]):
        length = math.sqrt(dot(vector, vector))
        assert abs(length - 1.0) < 1e-9, f"expected length 1.0, got {length}"


def test_empty_text_is_all_zeros_without_dividing_by_zero():
    """A text with no tokens gives a zero vector, not a ZeroDivisionError."""
    try:
        (vector,) = fake_embed(["?!  ..."])
    except ZeroDivisionError:
        raise AssertionError("a text with no tokens has length 0; divide by `length or 1.0`") from None
    assert vector == [0.0] * DIM, "expected 384 zeros for a text with no tokens"


def test_shared_words_mean_higher_similarity():
    """Texts that share words score higher than texts that share none; word order does not matter."""
    a, b, c, d = fake_embed(["bank loan", "loan bank", "banks lend money", "a bank loan against gold"])
    assert a == b, "a bag of words ignores order: 'bank loan' and 'loan bank' must be identical"
    assert abs(dot(a, c)) < 1e-9, f"'bank loan' and 'banks lend money' share no token, expected 0, got {dot(a, c)}"
    assert abs(dot(a, d) - 0.6324555320336759) < 1e-9, f"expected about 0.6325, got {dot(a, d)}"


def test_batched_yields_slices():
    """batched([1..5], 2) yields [1, 2], [3, 4], [5], and is a generator, not a list."""
    got = batched([1, 2, 3, 4, 5], 2)
    assert not isinstance(got, list), "batched should be a generator: use yield, do not build a list"
    assert list(got) == [[1, 2], [3, 4], [5]], "expected [[1, 2], [3, 4], [5]]"
    assert list(batched([], 3)) == [], "no items, no batches"


def test_search_finds_the_right_document():
    """Indexed with the fake embedder, "how often are identity records refreshed" finds the kyc chunk first."""
    pipeline = Pipeline(store=Store(), embed=fake_embed)
    pipeline.index(TOY_CHUNKS)
    results = pipeline.search("how often are identity records refreshed", k=2)
    assert len(results) == 2, f"expected k=2 results, got {len(results)}"
    assert results[0][0] == "kyc#0", f"expected kyc#0 first, got {results!r}"
    assert results[0][1] > results[1][1], "results must be sorted best first"
    top = pipeline.search("What is the mobile transfer limit?", k=1)
    assert top[0][0] == "transfers#0", f"expected transfers#0, got {top!r}"


def test_index_embeds_in_batches_through_the_injected_function():
    """index calls self.embed once per batch: 150 chunks at batch_size=64 are calls of 64, 64 and 22 texts."""
    calls: list[int] = []

    def counting_embed(texts: list[str]) -> list[list[float]]:
        calls.append(len(texts))
        return [[1.0, 0.0] for _ in texts]

    store = Store()
    pipeline = Pipeline(store=store, embed=counting_embed)
    pipeline.index([{"chunk_id": f"doc#{n}", "text": f"text {n}"} for n in range(150)])
    assert calls == [64, 64, 22], f"expected embed calls of 64, 64 and 22 texts, got {calls!r}"
    assert len(store.rows) == 150, f"expected 150 stored vectors, got {len(store.rows)}"


def test_search_uses_the_injected_embedder():
    """search sends [query] to self.embed and uses the vector that comes back."""
    seen: list[list[str]] = []

    def spy_embed(texts: list[str]) -> list[list[float]]:
        seen.append(texts)
        return [[0.0, 1.0] for _ in texts]

    store = Store()
    store.upsert(["east", "north"], [[1.0, 0.0], [0.0, 1.0]])
    pipeline = Pipeline(store=store, embed=spy_embed)
    got = pipeline.search("anything at all", k=1)
    assert seen == [["anything at all"]], f"embed should be called once with a one-item list, got {seen!r}"
    assert got == [("north", 1.0)], f"expected [('north', 1.0)], got {got!r}"
