import json

from challenge import build_records, fake_embed, parse_sentences


def test_one_item_per_line():
    """Two lines of text become a list of two sentences."""
    got = parse_sentences("Rain stopped play.\nSoak the dal.")
    want = ["Rain stopped play.", "Soak the dal."]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_strips_and_drops_blank_lines():
    """Spaces at the ends are removed, and blank or space-only lines are dropped."""
    got = parse_sentences("  The opener hit a six.  \n\n   \nServe the rice hot.\n")
    want = ["The opener hit a six.", "Serve the rice hot."]
    assert got == want, f"expected {want!r}, got {got!r}. Use line.strip() both as the value and as the test."


def test_empty_text_gives_empty_list():
    """Text with no sentences gives an empty list, not a list holding an empty string."""
    got = parse_sentences("\n\n")
    assert got == [], f"expected [], got {got!r}"


def test_fake_embed_counts_length_and_spaces():
    """fake_embed gives [length, spaces, 1.0] for each text."""
    got = fake_embed(["A good yorker", "ghee"])
    want = [[13.0, 2.0, 1.0], [4.0, 0.0, 1.0]]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_fake_embed_returns_floats():
    """Every number in a fake vector is a float, as a real model's would be."""
    got = fake_embed(["Rain stopped play."])
    assert len(got) == 1 and len(got[0]) == 3, f"expected one vector of three numbers, got {got!r}"
    kinds = [type(x).__name__ for x in got[0]]
    assert kinds == ["float", "float", "float"], f"expected three floats, got types {kinds!r}. Wrap the counts in float(...)."


def test_build_records_shape():
    """Each record has the keys id, text and vector, in that order, with ids from 0."""
    texts = ["cricket bat", "dal recipe"]
    vectors = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    got = build_records(texts, vectors)
    want = [
        {"id": 0, "text": "cricket bat", "vector": [1.0, 0.0, 0.0]},
        {"id": 1, "text": "dal recipe", "vector": [0.0, 1.0, 0.0]},
    ]
    assert got == want, f"expected {want!r}, got {got!r}"
    keys = list(got[0].keys())
    assert keys == ["id", "text", "vector"], f"keys should be in the order id, text, vector; got {keys!r}"


def test_whole_pipeline_writes_the_lessons_json():
    """Parsing, embedding and building records gives the JSON the lesson shows."""
    text = "The opener hit the first ball for six.\n\nSoak the dal for thirty minutes before cooking.\n"
    texts = parse_sentences(text)
    records = build_records(texts, fake_embed(texts))
    got = json.dumps(records)
    want = (
        '[{"id": 0, "text": "The opener hit the first ball for six.", "vector": [38.0, 7.0, 1.0]}, '
        '{"id": 1, "text": "Soak the dal for thirty minutes before cooking.", "vector": [47.0, 7.0, 1.0]}]'
    )
    assert got == want, f"expected\n{want}\ngot\n{got}"
