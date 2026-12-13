from challenge import Chunk, Document, chunk_document, chunk_text

LESSON_TEXT = (
    "Banks must verify identity.\n\n"
    "Records are refreshed every two years for high risk customers. "
    "Low risk customers are refreshed every ten years.\n\n"
    "Staff keep a copy."
)


def test_short_text_is_one_chunk():
    """Text shorter than max_chars comes back as a single chunk."""
    got = chunk_text("hello world")
    assert got == ["hello world"], f"expected ['hello world'], got {got!r}"


def test_empty_and_blank_text_give_no_chunks():
    """An empty or whitespace-only text gives an empty list, not a blank chunk."""
    assert chunk_text("") == [], f"expected [] for '', got {chunk_text('')!r}"
    assert chunk_text("  \n\n ") == [], f"expected [] for whitespace, got {chunk_text('  \n\n ')!r}"


def test_overlap_must_be_smaller_than_max_chars():
    """overlap equal to or above max_chars raises ValueError."""
    for overlap in (10, 11):
        try:
            got = chunk_text("abc", max_chars=10, overlap=overlap)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for max_chars=10, overlap={overlap}, got {got!r}")


def test_chunks_respect_max_chars():
    """No chunk is longer than max_chars."""
    chunks = chunk_text("word " * 2000, max_chars=500, overlap=50)
    assert len(chunks) > 1, "10000 characters at max_chars=500 must give several chunks"
    longest = max(len(chunk) for chunk in chunks)
    assert longest <= 500, f"a chunk has {longest} characters, more than max_chars=500. Did you split pieces to max_chars - overlap?"


def test_each_chunk_starts_with_the_tail_of_the_previous_one():
    """Every chunk after the first begins with the last `overlap` characters of the one before."""
    text = "\n\n".join(f"Paragraph {n}. " + "x" * 300 for n in range(10))
    chunks = chunk_text(text, max_chars=500, overlap=50)
    assert len(chunks) > 1, "expected several chunks"
    for i, (before, after) in enumerate(zip(chunks, chunks[1:])):
        assert after.startswith(before[-50:]), f"chunk {i + 1} starts with {after[:50]!r}, expected the tail {before[-50:]!r}"


def test_zero_overlap_repeats_nothing():
    """With overlap=0 the chunks join back into the original text."""
    text = "One. Two.\n\nThree four five. Six\nseven " * 40
    chunks = chunk_text(text, max_chars=100, overlap=0)
    assert "".join(chunks) == text, "with overlap=0, joining the chunks must rebuild the text exactly"


def test_lengths_are_characters_not_bytes():
    """Thirty rupee signs with max_chars=10, overlap=0 are three chunks of ten characters."""
    got = chunk_text("₹" * 30, max_chars=10, overlap=0)
    assert got == ["₹" * 10] * 3, f"expected 3 chunks of 10 characters, got lengths {[len(c) for c in got]}"


def test_no_separators_with_the_defaults():
    """4500 characters with no separator and the defaults give chunks of 1800, 2000 and 1100."""
    chunks = chunk_text("x" * 4500)
    lengths = [len(c) for c in chunks]
    assert lengths == [1800, 2000, 1100], f"expected [1800, 2000, 1100], got {lengths}"


def test_the_lesson_example():
    """The lesson's text at max_chars=60, overlap=10 gives exactly the four chunks printed in the lesson."""
    got = chunk_text(LESSON_TEXT, max_chars=60, overlap=10)
    want = [
        "Banks must verify identity.\n\nRecords are refreshed every ",
        "hed every two years for high risk customers. ",
        "ustomers. Low risk customers are refreshed every ten years.\n",
        "en years.\n\nStaff keep a copy.",
    ]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_chunk_document_copies_metadata_and_numbers_from_zero():
    """chunk_document gives ids doc_id#0, doc_id#1, ... and copies title and source into every chunk."""
    doc = Document(doc_id="kyc-2016", title="KYC Direction", source="https://example.com/kyc", date="2016-02-25", text=LESSON_TEXT)
    got = chunk_document(doc, max_chars=60, overlap=10)
    assert [c.chunk_id for c in got] == ["kyc-2016#0", "kyc-2016#1", "kyc-2016#2", "kyc-2016#3"], f"got ids {[c.chunk_id for c in got]!r}"
    assert all(isinstance(c, Chunk) for c in got), "every item must be a Chunk"
    assert got[1] == Chunk(
        chunk_id="kyc-2016#1",
        doc_id="kyc-2016",
        title="KYC Direction",
        source="https://example.com/kyc",
        text="hed every two years for high risk customers. ",
    ), f"second chunk is wrong: {got[1]!r}"


def test_chunk_document_uses_the_defaults():
    """Called with only a document, chunk_document uses max_chars=2000 and overlap=200."""
    doc = Document(doc_id="long", title="Long", source="https://example.com/long", text="x" * 4500)
    got = chunk_document(doc)
    assert [len(c.text) for c in got] == [1800, 2000, 1100], f"got lengths {[len(c.text) for c in got]}"
