from challenge import clean_text, extract_html

SAMPLE = """<html>
<head><title>Sample</title><style>p { color: red }</style></head>
<body>
<nav>Home | Notifications | Contact</nav>
<h1>Transfer limits</h1>
<p>The limit for a single mobile transfer is <b>100000</b> rupees.</p>
<p>Transfers to hospitals and schools have a higher limit of 500000 rupees.
   This paragraph is padded so the sample passes the minimum length check
   that guards against scanned PDFs with no text layer.</p>
<script>track("pageview")</script>
</body>
</html>
"""


def test_two_paragraphs_are_two_blocks():
    """Each <p> becomes one block, and blocks are separated by a blank line."""
    got = extract_html("<p>First.</p><p>Second.</p>")
    assert got == "First.\n\nSecond.", f"expected 'First.\\n\\nSecond.', got {got!r}"


def test_inline_tags_are_joined_with_a_space():
    """Text split by an inline tag such as <b> is joined with single spaces."""
    got = extract_html("<p>The limit is <b>100000</b> rupees.</p>")
    assert got == "The limit is 100000 rupees.", f"expected 'The limit is 100000 rupees.', got {got!r}"


def test_script_style_and_nav_are_dropped():
    """Nothing inside script, style or nav reaches the output."""
    got = extract_html("<style>p { color: red }</style><nav>Home | Contact</nav><p>Body text.</p><script>track(1)</script>")
    assert got == "Body text.", f"expected only 'Body text.', got {got!r}"


def test_text_outside_block_tags_is_ignored():
    """The page title and loose text in a div are not blocks."""
    got = extract_html("<title>Sample</title><div>loose text</div><h2>Heading</h2><div><p>Kept.</p> tail</div>")
    assert got == "Heading\n\nKept.", f"expected 'Heading\\n\\nKept.', got {got!r}"


def test_block_tags_inside_a_skip_tag_are_dropped():
    """A heading or list inside header, nav or footer is still skipped."""
    html = "<header><h1>Site name</h1><nav><li>Home</li></nav></header><h1>Real title</h1><footer><p>Copyright</p></footer>"
    got = extract_html(html)
    assert got == "Real title", f"expected 'Real title', got {got!r}. Count skip depth; do not reset it on the first closing tag."


def test_nested_blocks_are_not_counted_twice():
    """A paragraph inside a list item gives its text once."""
    got = extract_html("<ul><li><p>One</p></li><li>Two <b>bold</b></li></ul>")
    assert got == "One\n\nTwo bold", f"expected 'One\\n\\nTwo bold', got {got!r}"


def test_empty_blocks_and_table_cells():
    """Empty blocks are dropped and each table cell is its own block."""
    got = extract_html("<p>  </p><table><tr><td>Limit</td><td> 500000 </td></tr></table><p></p>")
    assert got == "Limit\n\n500000", f"expected 'Limit\\n\\n500000', got {got!r}"


def test_the_lesson_sample_page():
    """The lesson's sample.html, cleaned, gives exactly the text in the lesson's sample.json."""
    got = clean_text(extract_html(SAMPLE))
    want = (
        "Transfer limits\n\n"
        "The limit for a single mobile transfer is 100000 rupees.\n\n"
        "Transfers to hospitals and schools have a higher limit of 500000 rupees.\n"
        "This paragraph is padded so the sample passes the minimum length check\n"
        "that guards against scanned PDFs with no text layer."
    )
    assert got == want, f"expected {want!r}, got {got!r}"
