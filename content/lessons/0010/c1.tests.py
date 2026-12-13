import uuid

from challenge import Chunk, Collection, Hit, Point, SearchResult, point_id, search, upsert_chunks


def chunk(doc_id: str, text: str = "some text", n: int = 0) -> Chunk:
    return Chunk(chunk_id=f"{doc_id}#{n}", doc_id=doc_id, title=doc_id.title(), source=f"https://example.com/{doc_id}", text=text)


def test_point_id_is_a_deterministic_uuid():
    """point_id gives a valid UUID string, and the same one every time for the same chunk id."""
    got = point_id("kyc-2016#3")
    assert isinstance(got, str), f"expected a str, got {type(got).__name__}"
    assert got == "ae28a901-9370-5957-a491-b0acf682a49f", f"expected uuid5(NAMESPACE_URL, 'kyc-2016#3') = 'ae28a901-9370-5957-a491-b0acf682a49f', got {got!r}"
    assert str(uuid.UUID(got)) == got, "the result must be a canonical UUID string"
    assert point_id("kyc-2016#4") != got, "different chunk ids must give different point ids"


def test_upsert_stores_points_by_id():
    """Upserting two points with different ids leaves two points in the collection."""
    collection = Collection(dim=2)
    collection.upsert([Point("a", [1.0, 0.0], {"n": 1}), Point("b", [0.0, 1.0], {"n": 2})])
    assert collection.count() == 2, f"expected 2 points, got {collection.count()}"


def test_upsert_overwrites_the_same_id():
    """Upserting an id that already exists replaces the old point instead of adding one."""
    collection = Collection(dim=2)
    collection.upsert([Point("a", [1.0, 0.0], {"version": 1})])
    collection.upsert([Point("a", [0.0, 1.0], {"version": 2})])
    assert collection.count() == 1, f"same id twice should leave 1 point, got {collection.count()}"
    assert collection.points["a"].payload == {"version": 2}, f"the newer point should win, got {collection.points['a'].payload!r}"


def test_wrong_vector_size_is_rejected():
    """A 3-number vector in a 384-dimension collection raises ValueError with Qdrant's message."""
    collection = Collection(dim=384)
    try:
        collection.upsert([Point("a", [0.1, 0.2, 0.3], {})])
    except ValueError as exc:
        assert str(exc) == "Vector dimension error: expected dim: 384, got 3", f"wrong message: {exc}"
    else:
        raise AssertionError("expected ValueError for a vector of the wrong size")
    assert collection.count() == 0, "the bad point must not be stored"


def test_query_ranks_by_cosine_best_first():
    """query returns Hits sorted from the highest cosine score to the lowest."""
    collection = Collection(dim=2)
    collection.upsert([
        Point("east", [1.0, 0.0], {"name": "east"}),
        Point("north", [0.0, 1.0], {"name": "north"}),
        Point("north-east", [1.0, 1.0], {"name": "north-east"}),
    ])
    hits = collection.query([0.0, 2.0], limit=3)
    assert all(isinstance(h, Hit) for h in hits), "query must return Hit objects"
    names = [h.payload["name"] for h in hits]
    assert names == ["north", "north-east", "east"], f"expected north, north-east, east; got {names!r}"
    assert abs(hits[0].score - 1.0) < 1e-9, f"same direction should score 1.0 whatever the length, got {hits[0].score}"
    assert abs(hits[1].score - 0.7071067811865475) < 1e-9, f"45 degrees should score about 0.7071, got {hits[1].score}"
    assert abs(hits[2].score) < 1e-9, f"a right angle should score 0, got {hits[2].score}"


def test_query_respects_limit():
    """limit caps the number of hits, and a limit above the point count returns them all."""
    collection = Collection(dim=2)
    collection.upsert([Point(str(i), [1.0, float(i)], {"i": i}) for i in range(5)])
    top = collection.query([1.0, 0.0], limit=2)
    assert [h.payload["i"] for h in top] == [0, 1], f"expected the two closest points, got {[h.payload['i'] for h in top]!r}"
    assert len(collection.query([1.0, 0.0], limit=50)) == 5, "a limit above the point count should return every point"


def test_upsert_chunks_uses_point_ids_and_chunk_payloads():
    """upsert_chunks stores each chunk under point_id(chunk_id) with the chunk's fields as a plain dict."""
    collection = Collection(dim=2)
    kyc = chunk("kyc", "Identity records are refreshed every two years.")
    upsert_chunks(collection, [kyc, chunk("limits")], [[1.0, 0.0], [0.0, 1.0]])
    assert collection.count() == 2, f"expected 2 points, got {collection.count()}"
    stored = collection.points.get(point_id("kyc#0"))
    assert stored is not None, f"expected a point under point_id('kyc#0'); ids are {list(collection.points)!r}"
    assert stored.vector == [1.0, 0.0], f"wrong vector for kyc#0: {stored.vector!r}"
    assert type(stored.payload) is dict, f"payload must be a plain dict (asdict), got {type(stored.payload).__name__}"
    assert stored.payload == {
        "chunk_id": "kyc#0", "doc_id": "kyc", "title": "Kyc",
        "source": "https://example.com/kyc", "text": "Identity records are refreshed every two years.",
    }, f"wrong payload: {stored.payload!r}"


def test_indexing_twice_does_not_duplicate():
    """Running upsert_chunks twice on the same chunks leaves the point count unchanged."""
    collection = Collection(dim=2)
    chunks = [chunk("kyc"), chunk("limits"), chunk("limits", n=1)]
    vectors = [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
    upsert_chunks(collection, chunks, vectors)
    upsert_chunks(collection, chunks, vectors)
    assert collection.count() == 3, f"indexing the same 3 chunks twice should leave 3 points, got {collection.count()}"


def test_mismatched_lengths_raise():
    """Three chunks with two vectors raise ValueError instead of silently dropping a chunk."""
    collection = Collection(dim=2)
    try:
        upsert_chunks(collection, [chunk("a"), chunk("b"), chunk("c")], [[1.0, 0.0], [0.0, 1.0]])
    except ValueError:
        return
    raise AssertionError(f"expected ValueError; instead {collection.count()} points were stored. Use zip(..., strict=True).")


def test_search_returns_search_results_with_scores():
    """search returns SearchResult objects: the chunk fields plus the score, best first."""
    collection = Collection(dim=2)
    upsert_chunks(collection, [chunk("kyc"), chunk("limits"), chunk("lockers")], [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    results = search(collection, [0.9, 0.1], k=2)
    assert len(results) == 2, f"expected k=2 results, got {len(results)}"
    assert all(isinstance(r, SearchResult) for r in results), f"expected SearchResult objects, got {[type(r).__name__ for r in results]!r}"
    assert [r.doc_id for r in results] == ["kyc", "lockers"], f"expected kyc then lockers, got {[r.doc_id for r in results]!r}"
    assert results[0].source == "https://example.com/kyc", "the payload fields must come back on the result"
    assert abs(results[0].score - 0.9938837346736189) < 1e-9, f"expected score about 0.99388, got {results[0].score}"
    assert results[0].score > results[1].score, "results must be sorted best first"
