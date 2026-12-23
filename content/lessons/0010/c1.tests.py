from challenge import Chunk, Hit, Record, SearchResult, VectorIndex, search, upsert_chunks


def chunk(doc_id: str, text: str = "some text", n: int = 0) -> Chunk:
    return Chunk(chunk_id=f"{doc_id}#{n}", doc_id=doc_id, title=doc_id.title(), source=f"https://example.com/{doc_id}", text=text)


def test_put_stores_records_by_key():
    """Putting two records with different keys leaves two records in the index."""
    index = VectorIndex(dimension=2)
    index.put([Record("a", [1.0, 0.0], {"n": 1}), Record("b", [0.0, 1.0], {"n": 2})])
    assert index.count() == 2, f"expected 2 records, got {index.count()}"


def test_put_overwrites_the_same_key():
    """Putting a key that already exists replaces the old record instead of adding one."""
    index = VectorIndex(dimension=2)
    index.put([Record("a", [1.0, 0.0], {"version": 1})])
    index.put([Record("a", [0.0, 1.0], {"version": 2})])
    assert index.count() == 1, f"same key twice should leave 1 record, got {index.count()}"
    assert index.records["a"].metadata == {"version": 2}, f"the newer record should win, got {index.records['a'].metadata!r}"


def test_wrong_vector_size_is_rejected():
    """A 3-number vector in a 256-dimension index raises ValueError with the sizes in the message."""
    index = VectorIndex(dimension=256)
    try:
        index.put([Record("a", [0.1, 0.2, 0.3], {})])
    except ValueError as exc:
        assert str(exc) == "expected 256 numbers, got 3", f"wrong message: {exc}"
    else:
        raise AssertionError("expected ValueError for a vector of the wrong size")
    assert index.count() == 0, "the bad record must not be stored"


def test_query_reports_distance_nearest_first():
    """query returns Hits sorted from the smallest cosine distance to the largest."""
    index = VectorIndex(dimension=2)
    index.put([
        Record("east", [1.0, 0.0], {"name": "east"}),
        Record("north", [0.0, 1.0], {"name": "north"}),
        Record("north-east", [1.0, 1.0], {"name": "north-east"}),
    ])
    hits = index.query([0.0, 2.0], top_k=3)
    assert all(isinstance(h, Hit) for h in hits), "query must return Hit objects"
    keys = [h.key for h in hits]
    assert keys == ["north", "north-east", "east"], f"expected north, north-east, east; got {keys!r}. Smallest distance comes first."
    assert abs(hits[0].distance) < 1e-9, f"same direction is distance 0 whatever the length, got {hits[0].distance}"
    assert abs(hits[1].distance - 0.2928932188134525) < 1e-9, f"45 degrees is distance 1 - 0.7071 = 0.2929, got {hits[1].distance}"
    assert abs(hits[2].distance - 1.0) < 1e-9, f"a right angle is distance 1, got {hits[2].distance}"
    assert hits[0].metadata == {"name": "north"}, f"a hit carries the record's metadata, got {hits[0].metadata!r}"


def test_query_respects_top_k():
    """top_k caps the number of hits, and a top_k above the record count returns them all."""
    index = VectorIndex(dimension=2)
    index.put([Record(str(i), [1.0, float(i)], {"i": i}) for i in range(5)])
    top = index.query([1.0, 0.0], top_k=2)
    assert [h.metadata["i"] for h in top] == [0, 1], f"expected the two nearest records, got {[h.metadata['i'] for h in top]!r}"
    assert len(index.query([1.0, 0.0], top_k=50)) == 5, "a top_k above the record count should return every record"


def test_upsert_chunks_uses_chunk_ids_as_keys():
    """upsert_chunks stores each chunk under its chunk_id with the chunk's fields as a plain dict."""
    index = VectorIndex(dimension=2)
    kyc = chunk("kyc", "Identity records are refreshed every two years.")
    upsert_chunks(index, [kyc, chunk("limits")], [[1.0, 0.0], [0.0, 1.0]])
    assert index.count() == 2, f"expected 2 records, got {index.count()}"
    stored = index.records.get("kyc#0")
    assert stored is not None, f"expected a record under the key 'kyc#0'; keys are {list(index.records)!r}"
    assert stored.vector == [1.0, 0.0], f"wrong vector for kyc#0: {stored.vector!r}"
    assert type(stored.metadata) is dict, f"metadata must be a plain dict (asdict), got {type(stored.metadata).__name__}"
    assert stored.metadata == {
        "chunk_id": "kyc#0", "doc_id": "kyc", "title": "Kyc",
        "source": "https://example.com/kyc", "text": "Identity records are refreshed every two years.",
    }, f"wrong metadata: {stored.metadata!r}"


def test_indexing_twice_does_not_duplicate():
    """Running upsert_chunks twice on the same chunks leaves the record count unchanged."""
    index = VectorIndex(dimension=2)
    chunks = [chunk("kyc"), chunk("limits"), chunk("limits", n=1)]
    vectors = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
    upsert_chunks(index, chunks, vectors)
    upsert_chunks(index, chunks, vectors)
    assert index.count() == 3, f"indexing the same 3 chunks twice should leave 3 records, got {index.count()}"


def test_mismatched_lengths_raise():
    """Three chunks with two vectors raise ValueError instead of silently dropping a chunk."""
    index = VectorIndex(dimension=2)
    try:
        upsert_chunks(index, [chunk("a"), chunk("b"), chunk("c")], [[1.0, 0.0], [0.0, 1.0]])
    except ValueError:
        return
    raise AssertionError(f"expected ValueError; instead {index.count()} records were stored. Use zip(..., strict=True).")


def test_search_turns_distance_back_into_a_score():
    """search returns SearchResult objects: the chunk fields plus score = 1 - distance, best first."""
    index = VectorIndex(dimension=2)
    upsert_chunks(index, [chunk("kyc"), chunk("limits"), chunk("lockers")], [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    results = search(index, [0.9, 0.1], k=2)
    assert len(results) == 2, f"expected k=2 results, got {len(results)}"
    assert all(isinstance(r, SearchResult) for r in results), f"expected SearchResult objects, got {[type(r).__name__ for r in results]!r}"
    assert [r.doc_id for r in results] == ["kyc", "lockers"], f"expected kyc then lockers, got {[r.doc_id for r in results]!r}"
    assert results[0].source == "https://example.com/kyc", "the metadata fields must come back on the result"
    assert abs(results[0].score - 0.9938837346736189) < 1e-9, f"expected score about 0.99388 (1 - distance), got {results[0].score}"
    assert results[0].score > results[1].score, "results must be sorted best first: the highest score is the smallest distance"
