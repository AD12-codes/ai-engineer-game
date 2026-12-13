from challenge import SEPARATORS, split_recursive

LESSON_TEXT = (
    "Banks must verify identity.\n\n"
    "Records are refreshed every two years for high risk customers. "
    "Low risk customers are refreshed every ten years.\n\n"
    "Staff keep a copy."
)


def test_text_that_fits_is_one_piece():
    """A text no longer than max_chars comes back whole, as a one-item list."""
    got = split_recursive("hello world", 50, SEPARATORS)
    assert got == ["hello world"], f"expected ['hello world'], got {got!r}"
    got = split_recursive("exactly10!", 10, SEPARATORS)
    assert got == ["exactly10!"], f"a text of exactly max_chars fits; got {got!r}"


def test_no_separators_means_fixed_slices():
    """With an empty separator list the text is cut every max_chars characters."""
    got = split_recursive("abcdefgh", 3, [])
    assert got == ["abc", "def", "gh"], f"expected ['abc', 'def', 'gh'], got {got!r}"


def test_separator_stays_on_the_left_piece():
    """Each piece keeps the separator that followed it; the last piece has none."""
    got = split_recursive("One. Two. Three", 6, [". ", " "])
    assert got == ["One. ", "Two. ", "Three"], f"expected ['One. ', 'Two. ', 'Three'], got {got!r}"


def test_long_part_falls_to_the_next_separator():
    """A part that is still too long is split again with the remaining separators."""
    got = split_recursive("aaaa\n\nbbbb cccc", 6, ["\n\n", " "])
    assert got == ["aaaa\n\n", "bbbb ", "cccc"], f"expected ['aaaa\\n\\n', 'bbbb ', 'cccc'], got {got!r}"


def test_empty_parts_are_skipped():
    """A text that ends with the separator does not produce an empty piece."""
    got = split_recursive("aaaa\n\nbbbb\n\n", 6, SEPARATORS)
    assert got == ["aaaa\n\n", "bbbb\n\n"], f"expected ['aaaa\\n\\n', 'bbbb\\n\\n'], got {got!r}"


def test_no_separator_anywhere_falls_through_to_slices():
    """A long run with none of the separators in it ends up as fixed slices."""
    got = split_recursive("x" * 25, 10, SEPARATORS)
    assert got == ["x" * 10, "x" * 10, "x" * 5], f"expected slices of 10, 10 and 5, got lengths {[len(p) for p in got]}"


def test_the_lesson_example_at_50():
    """The lesson's text with max_chars=50 gives exactly the 14 pieces printed in the lesson."""
    got = split_recursive(LESSON_TEXT, 50, SEPARATORS)
    want = [
        "Banks must verify identity.\n\n",
        "Records ", "are ", "refreshed ", "every ", "two ", "years ", "for ", "high ", "risk ", "customers. ",
        "Low risk customers are refreshed every ten years.\n",
        "\n",
        "Staff keep a copy.",
    ]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_pieces_lose_no_characters_and_respect_the_limit():
    """Joining the pieces gives back the text exactly, and no piece is longer than max_chars."""
    text = "One. Two.\n\nThree four five. Six\nseven " * 40
    pieces = split_recursive(text, 60, SEPARATORS)
    assert "".join(pieces) == text, "joining the pieces must rebuild the text; a separator was dropped or doubled"
    longest = max(len(p) for p in pieces)
    assert longest <= 60, f"a piece has {longest} characters, more than max_chars=60"


def test_lengths_are_characters_not_bytes():
    """Thirty rupee signs (90 bytes in UTF-8) with max_chars=10 are three pieces of ten."""
    got = split_recursive("₹" * 30, 10, SEPARATORS)
    assert got == ["₹" * 10] * 3, f"expected 3 pieces of 10 characters, got lengths {[len(p) for p in got]}"
