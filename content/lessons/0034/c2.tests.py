from challenge import confusion, precision, recall, top_confusions

LABELS = ["focused", "away", "down"]
GOLD = ["focused", "focused", "away", "away", "away", "down"]
PRED = ["focused", "away", "away", "down", "down", "down"]

# The student from the lesson, on val: rows are the teacher's label.
FIVE = ["focused", "away", "down", "slouch", "absent"]
LESSON = [
    [41, 1, 0, 1, 0],
    [9, 21, 10, 0, 0],
    [0, 0, 27, 0, 0],
    [8, 0, 0, 20, 0],
    [0, 0, 0, 0, 19],
]


def test_rows_are_the_right_answer():
    """confusion counts each pair with the gold label choosing the row and the prediction the column."""
    got = confusion(GOLD, PRED, LABELS)
    want = [[1, 1, 0], [0, 1, 2], [0, 0, 1]]
    assert got == want, f"expected {want}, got {got}. Rows are gold, columns are predictions."


def test_rows_are_separate_lists():
    """Every row is its own list, so adding to one cell does not change another row."""
    got = confusion(["down"], ["down"], LABELS)
    assert got == [[0, 0, 0], [0, 0, 0], [0, 0, 1]], (
        f"expected only the bottom right cell to be 1, got {got}. [[0] * n] * n repeats one row n times.")


def test_lengths_must_match():
    """Five gold labels and four predictions raise ValueError."""
    try:
        got = confusion(GOLD, PRED[:-1], LABELS)
    except ValueError:
        return
    assert False, f"expected ValueError for lists of different lengths, got {got}"


def test_precision_reads_down_a_column():
    """Precision is the diagonal cell over the column total."""
    m = confusion(GOLD, PRED, LABELS)
    assert abs(precision(m, 1) - 0.5) < 1e-9, f"'away' was said twice and right once: expected 0.5, got {precision(m, 1)}"
    assert abs(precision(m, 2) - 1 / 3) < 1e-9, f"'down' was said three times and right once: expected 0.333, got {precision(m, 2)}"
    got = precision(LESSON, 1)
    assert abs(got - 21 / 22) < 1e-9, f"lesson matrix, 'away': expected 21 / 22 = 0.955, got {got}"


def test_recall_reads_along_a_row():
    """Recall is the diagonal cell over the row total."""
    m = confusion(GOLD, PRED, LABELS)
    assert abs(recall(m, 1) - 1 / 3) < 1e-9, f"three frames were 'away' and one was found: expected 0.333, got {recall(m, 1)}"
    assert abs(recall(m, 2) - 1.0) < 1e-9, f"the one 'down' frame was found: expected 1.0, got {recall(m, 2)}"
    got = recall(LESSON, 1)
    assert abs(got - 21 / 40) < 1e-9, f"lesson matrix, 'away': expected 21 / 40 = 0.525, got {got}"


def test_a_label_never_predicted_or_never_seen_scores_zero():
    """Dividing by an empty column or an empty row gives 0.0, not an error."""
    m = [[2, 0, 0], [3, 0, 0], [0, 0, 0]]
    assert precision(m, 1) == 0.0, f"the model never said label 1: expected precision 0.0, got {precision(m, 1)}"
    assert recall(m, 2) == 0.0, f"no frame has label 2: expected recall 0.0, got {recall(m, 2)}"
    assert precision(m, 2) == 0.0, f"label 2 never appears at all: expected precision 0.0, got {precision(m, 2)}"


def test_top_confusions_names_the_worst_pairs():
    """The largest off-diagonal cells of the lesson's matrix, biggest first."""
    got = [tuple(cell) for cell in top_confusions(LESSON, FIVE)]
    want = [("away", "down", 10), ("away", "focused", 9), ("slouch", "focused", 8)]
    assert got == want, f"expected {want}, got {got}"


def test_top_confusions_skips_zeros_and_keeps_table_order_on_ties():
    """Zero cells are left out, the diagonal is ignored, and equal counts stay in reading order."""
    got = [tuple(cell) for cell in top_confusions(LESSON, FIVE, k=10)]
    want = [("away", "down", 10), ("away", "focused", 9), ("slouch", "focused", 8),
            ("focused", "away", 1), ("focused", "slouch", 1)]
    assert got == want, f"expected {want}, got {got}"
    assert top_confusions([[5, 0], [0, 5]], ["a", "b"]) == [], "a perfect matrix has no confusions: expected []"
