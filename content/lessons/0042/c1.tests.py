from challenge import classify, to_result

ITEM = {
    "content": {"type": "TEXT", "text": "The limit is 100000 rupees."},
    "location": {"type": "S3", "s3Location": {"uri": "s3://docs/kb/transfers.txt"}},
    "score": 0.71,
}


def test_to_result_maps_every_field():
    """A complete entry becomes a dict with doc_id, chunk_id, source, text and score."""
    got = to_result(1, ITEM)
    want = {
        "doc_id": "transfers", "chunk_id": "transfers#kb1", "source": "s3://docs/kb/transfers.txt",
        "text": "The limit is 100000 rupees.", "score": 0.71,
    }
    assert got == want, f"expected {want!r}, got {got!r}"


def test_doc_id_is_the_stem_and_rank_is_in_the_chunk_id():
    """Only the last suffix is removed from the file name, and the rank ends the chunk_id."""
    item = {**ITEM, "location": {"s3Location": {"uri": "s3://docs/kb/2024/form-a2.v2.txt"}}}
    got = to_result(3, item)
    assert got["doc_id"] == "form-a2.v2", f"expected 'form-a2.v2', got {got['doc_id']!r}"
    assert got["chunk_id"] == "form-a2.v2#kb3", f"expected 'form-a2.v2#kb3', got {got['chunk_id']!r}"


def test_missing_location_text_and_score_get_defaults():
    """An entry with no location, no text and no score still maps, with empty and zero values."""
    got = to_result(2, {"content": {"type": "IMAGE"}})
    want = {"doc_id": "", "chunk_id": "#kb2", "source": "", "text": "", "score": 0.0}
    assert got == want, f"expected {want!r}, got {got!r}"
    partial = to_result(1, {"content": {"text": "x"}, "location": {"type": "S3"}})
    assert partial["doc_id"] == "", f"a location without s3Location should give doc_id '', got {partial['doc_id']!r}"


def test_found_when_one_chunk_holds_the_whole_quote():
    """classify is 'found' when a chunk of the right document contains the evidence, whitespace aside."""
    results = [{"doc_id": "transfers", "text": "The limit for a single\nmobile  transfer is 100000 rupees."}]
    got = classify(results, "transfers", "single mobile transfer is 100000 rupees")
    assert got == "found", f"expected 'found' (normalise both sides first), got {got!r}"


def test_in_pieces_when_a_boundary_cuts_the_quote():
    """classify is 'in pieces' when the words are all there but no single chunk has the quote."""
    results = [
        {"doc_id": "transfers", "text": "The limit for a single mobile"},
        {"doc_id": "transfers", "text": "transfer is 100000 rupees."},
    ]
    got = classify(results, "transfers", "single mobile transfer is 100000 rupees")
    assert got == "in pieces", f"expected 'in pieces', got {got!r}"


def test_other_documents_do_not_count():
    """A chunk from another document that contains the quote is not a hit."""
    results = [{"doc_id": "complaints", "text": "single mobile transfer is 100000 rupees"}]
    got = classify(results, "transfers", "single mobile transfer is 100000 rupees")
    assert got == "not retrieved", f"expected 'not retrieved' (wrong document), got {got!r}"
    assert classify([], "transfers", "anything") == "not retrieved", "no results at all is 'not retrieved'"


def test_a_missing_word_means_not_retrieved():
    """If even one word of the evidence is in no chunk of the document, it was not retrieved."""
    results = [
        {"doc_id": "transfers", "text": "The limit for a single mobile"},
        {"doc_id": "transfers", "text": "transfer is capped."},
    ]
    got = classify(results, "transfers", "single mobile transfer is 100000 rupees")
    assert got == "not retrieved", f"expected 'not retrieved' ('100000' and 'rupees' are nowhere), got {got!r}"
