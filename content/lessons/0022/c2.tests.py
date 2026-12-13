from challenge import HEADER, RULE, results_table, speed_up


def close(got, want, tol=1e-9):
    return isinstance(got, (int, float)) and abs(got - want) <= tol


def test_time_speed_up_is_python_over_rust():
    """For a time, 444.0 ms in Python against 83.9 ms in Rust is about 5.29 times faster."""
    got = speed_up(444.0, 83.9)
    assert close(got, 444.0 / 83.9), f"expected 444.0 / 83.9 = 5.2920..., got {got!r}"


def test_a_loss_is_below_one():
    """When Rust is slower (12.2 ms against 11.7 ms) the ratio is below 1, and it is still reported."""
    got = speed_up(11.7, 12.2)
    assert close(got, 11.7 / 12.2), f"expected 11.7 / 12.2 = 0.9590..., got {got!r}"
    assert got < 1, "a ratio below 1 says Rust lost this row"


def test_throughput_flips_the_ratio():
    """For texts per second, more is better: 900 in Rust against 600 in Python is 1.5 times."""
    got = speed_up(600.0, 900.0, higher_is_better=True)
    assert close(got, 1.5), f"expected 900 / 600 = 1.5 when higher is better, got {got!r}"


LESSON_ROWS = [
    {"task": "Chunk, paragraphs (ms)", "python": 11.7, "rust": 12.2},
    {"task": "Chunk, sentences (ms)", "python": 48.9, "rust": 27.6},
    {"task": "Chunk, words (ms)", "python": 444.0, "rust": 83.9},
]


def test_table_starts_with_header_and_rule():
    """The first two lines are HEADER and RULE, and an empty list gives just those two."""
    got = results_table([])
    assert got == HEADER + "\n" + RULE, f"expected the header and the rule joined by one newline, got {got!r}"


def test_table_reproduces_the_lessons_chunker_run():
    """The lesson's three chunker rows come out as 1.0x, 1.8x and 5.3x."""
    got = results_table(LESSON_ROWS)
    want = "\n".join([
        HEADER,
        RULE,
        "| Chunk, paragraphs (ms) | 11.7 | 12.2 | 1.0x |",
        "| Chunk, sentences (ms) | 48.9 | 27.6 | 1.8x |",
        "| Chunk, words (ms) | 444.0 | 83.9 | 5.3x |",
    ])
    assert got == want, f"expected:\n{want}\n\ngot:\n{got}"


def test_table_formats_one_decimal_and_no_trailing_newline():
    """Whole numbers are shown with one decimal (256 becomes 256.0) and the text does not end with a newline."""
    got = results_table([{"task": "Rerank 20, median (ms)", "python": 256, "rust": 128}])
    last = got.splitlines()[-1]
    assert last == "| Rerank 20, median (ms) | 256.0 | 128.0 | 2.0x |", f"got row {last!r}"
    assert not got.endswith("\n"), "join the lines with newlines; do not add one at the end"


def test_table_handles_throughput_rows():
    """A row marked higher_is_better uses rust / python for its speed-up."""
    got = results_table([
        {"task": "Embed 256 chunks (texts/s)", "python": 600.0, "rust": 900.0, "higher_is_better": True},
        {"task": "Chunk, words (ms)", "python": 444.0, "rust": 83.9},
    ])
    rows = got.splitlines()[2:]
    assert rows[0] == "| Embed 256 chunks (texts/s) | 600.0 | 900.0 | 1.5x |", f"throughput row was {rows[0]!r}"
    assert rows[1] == "| Chunk, words (ms) | 444.0 | 83.9 | 5.3x |", f"a row without the flag is a time: {rows[1]!r}"
