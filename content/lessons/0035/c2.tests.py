from challenge import best_fit, bits_per_weight, size_gb, size_table

TYPES = [("F16", 16.0), ("Q8_0", 8.5), ("Q4_K_M", 4.89)]
PARAMS = 1.54e9


def close(a, b, tol=1e-9):
    return abs(a - b) < tol


def test_bits_per_weight_with_a_scale_per_block():
    """32 weights of 8 bits plus one 16-bit scale cost 8.5 bits per weight."""
    got = bits_per_weight(8, 32)
    assert close(got, 8.5), f"expected (8 * 32 + 16) / 32 = 8.5, got {got!r}"


def test_bits_per_weight_depends_on_block_size():
    """Smaller blocks spread the scale over fewer weights, so each weight costs more."""
    assert close(bits_per_weight(4, 32), 4.5), f"expected 4.5 for 4 bits in blocks of 32, got {bits_per_weight(4, 32)!r}"
    assert close(bits_per_weight(4, 8), 6.0), f"expected 6.0 for 4 bits in blocks of 8, got {bits_per_weight(4, 8)!r}"
    assert close(bits_per_weight(4, 16, scale_bits=32), 6.0), "a 32-bit scale over 16 weights adds 2 bits each"


def test_size_gb_for_the_lesson_model():
    """1.54 billion parameters at 16 bits per weight is 3.08 GB."""
    got = size_gb(PARAMS, 16.0)
    assert close(got, 3.08), f"expected 1.54e9 * 16 / 8 / 1e9 = 3.08, got {got!r}"


def test_size_gb_for_the_interview_question():
    """A 7B model at 4 bits per weight is 3.5 GB, and at 4.89 it is about 4.28 GB."""
    assert close(size_gb(7e9, 4.0), 3.5), f"expected 3.5, got {size_gb(7e9, 4.0)!r}. Bits to bytes is a division by 8."
    assert close(size_gb(7e9, 4.89), 4.27875), f"expected 4.27875, got {size_gb(7e9, 4.89)!r}"


def test_size_table_matches_the_lesson_output():
    """size_table prints the lesson's three lines for 1.54e9 parameters."""
    got = size_table(PARAMS, TYPES)
    want = ["F16      3.08 GB", "Q8_0     1.64 GB", "Q4_K_M   0.94 GB"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_size_table_keeps_the_given_order():
    """size_table follows the order of the types it is given and pads a large size to the same width."""
    got = size_table(70e9, [("Q4_K_M", 4.89), ("F16", 16.0)])
    want = ["Q4_K_M  42.79 GB", "F16     140.00 GB"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_best_fit_picks_the_most_precise_type_that_fits():
    """With 2 GB to spend, Q8_0 (1.64 GB) wins: F16 is too big and Q4_K_M is less precise."""
    got = best_fit(PARAMS, TYPES, 2.0)
    assert got == "Q8_0", f"expected 'Q8_0', got {got!r}"
    assert best_fit(PARAMS, TYPES, 1.0) == "Q4_K_M", "with 1 GB only Q4_K_M (0.94 GB) fits"
    assert best_fit(PARAMS, TYPES, 8.0) == "F16", "with 8 GB everything fits, so take the full-precision file"


def test_best_fit_returns_none_when_nothing_fits():
    """A budget smaller than the smallest file gives None."""
    got = best_fit(PARAMS, TYPES, 0.5)
    assert got is None, f"expected None, got {got!r}"


def test_best_fit_does_not_depend_on_order():
    """The answer is the same when the types are listed smallest first, and a size equal to the budget fits."""
    shuffled = [("Q4_K_M", 4.89), ("F16", 16.0), ("Q8_0", 8.5)]
    assert best_fit(PARAMS, shuffled, 2.0) == "Q8_0", f"expected 'Q8_0' whatever the order, got {best_fit(PARAMS, shuffled, 2.0)!r}"
    assert best_fit(PARAMS, shuffled, 8.0) == "F16", "expected 'F16' whatever the order"
    assert best_fit(1e9, [("Q8", 8.0), ("Q4", 4.0)], 1.0) == "Q8", "1e9 parameters at 8 bits is exactly 1.0 GB, which fits a 1.0 GB budget"
