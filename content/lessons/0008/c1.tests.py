from challenge import clean_text, slugify


def test_runs_of_spaces_and_tabs_become_one_space():
    """Spaces and tabs in a row collapse to a single space."""
    got = clean_text("a  b\t\tc \t d")
    assert got == "a b c d", f"expected 'a b c d', got {got!r}"


def test_the_lesson_example():
    """clean_text("a  b\\t c \\n\\n\\n\\n d\\r\\n") is "a b c\\n\\nd"."""
    got = clean_text("a  b\t c \n\n\n\n d\r\n")
    assert got == "a b c\n\nd", f"expected 'a b c\\n\\nd', got {got!r}"


def test_single_newline_and_blank_line_are_kept():
    """One newline stays one newline and one blank line stays one blank line."""
    got = clean_text("line one\nline two\n\nnext paragraph")
    assert got == "line one\nline two\n\nnext paragraph", f"line breaks must survive, got {got!r}"


def test_windows_line_endings_and_nbsp():
    """\\r\\n becomes \\n and a non-breaking space becomes a normal space."""
    got = clean_text("Rs. 500\r\nper month\r\n\r\nNext")
    assert got == "Rs. 500\nper month\n\nNext", f"expected 'Rs. 500\\nper month\\n\\nNext', got {got!r}"


def test_blank_lines_that_hold_spaces():
    """Lines containing only spaces count as blank: "one\\n \\n \\ntwo" becomes "one\\n\\ntwo"."""
    got = clean_text("one\n \n \ntwo")
    assert got == "one\n\ntwo", f"expected 'one\\n\\ntwo', got {got!r}. Remove spaces next to newlines before you collapse the newlines."


def test_indented_wrapped_lines():
    """Indentation after a line break is removed, as in wrapped HTML source."""
    got = clean_text("  higher limit of 500000 rupees.\n   This paragraph is padded  ")
    assert got == "higher limit of 500000 rupees.\nThis paragraph is padded", f"got {got!r}"


def test_slugify_the_lesson_example():
    """slugify("Master Direction (KYC) 2016") is "master-direction-kyc-2016"."""
    got = slugify("Master Direction (KYC) 2016")
    assert got == "master-direction-kyc-2016", f"expected 'master-direction-kyc-2016', got {got!r}"


def test_slugify_trims_dashes_at_both_ends():
    """Punctuation at the ends leaves no leading or trailing dash."""
    got = slugify("__Form A2__")
    assert got == "form-a2", f"expected 'form-a2', got {got!r}"
    got = slugify("kyc-2016")
    assert got == "kyc-2016", f"an id that is already a slug must not change, got {got!r}"
