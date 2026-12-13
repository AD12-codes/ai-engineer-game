from challenge import dequantise, max_error, quantise, quantise_blocks

W = [1.27, -0.64, 0.317, 0.0]
# 16 small weights and one outlier in the second half
SMALL = [0.011, -0.020, 0.015, -0.005, 0.020, -0.012, 0.008, -0.018]
MIXED = SMALL + [4.0, -0.020, 0.015, -0.005, 0.020, -0.012, 0.008, -0.018]


def close(a, b, tol=1e-9):
    return abs(a - b) < tol


def test_quantise_eight_bits():
    """quantise([1.27, -0.64, 0.317, 0.0], 8) gives [127, -64, 32, 0] with scale 0.01."""
    ints, scale = quantise(W, 8)
    assert close(scale, 0.01), f"expected scale 1.27 / 127 = 0.01, got {scale!r}"
    assert ints == [127, -64, 32, 0], f"expected [127, -64, 32, 0], got {ints!r}"
    assert all(isinstance(q, int) for q in ints), f"the stored values must be ints, got {ints!r}"


def test_largest_weight_lands_on_qmax():
    """With 4 bits the integers run from -7 to 7, and the largest weight in size maps to 7 or -7."""
    ints, scale = quantise([0.2, -1.4, 0.75], 4)
    assert close(scale, 0.2), f"expected scale 1.4 / 7 = 0.2, got {scale!r}"
    assert ints == [1, -7, 4], f"expected [1, -7, 4] (0.75 / 0.2 is 3.75 steps), got {ints!r}"
    assert min(ints) >= -7 and max(ints) <= 7, f"4-bit values must stay within -7..7, got {ints!r}"


def test_negative_weights_round_to_nearest():
    """Negative weights round to the nearest integer, not towards zero or upwards."""
    ints, scale = quantise([-0.26, -0.24, 1.0], 4)
    want = [-2, -2, 7]
    assert ints == want, f"scale is 1/7, so -0.26 and -0.24 are -1.82 and -1.68 steps: expected {want!r}, got {ints!r}"


def test_all_zero_weights_use_scale_one():
    """A list of zeros quantises to zeros with a scale of 1.0, without dividing by zero."""
    ints, scale = quantise([0.0, 0.0, 0.0], 8)
    assert ints == [0, 0, 0] and scale == 1.0, f"expected ([0, 0, 0], 1.0), got ({ints!r}, {scale!r})"


def test_dequantise_multiplies_by_the_scale():
    """dequantise([127, -64, 32, 0], 0.01) gives [1.27, -0.64, 0.32, 0.0]."""
    got = dequantise([127, -64, 32, 0], 0.01)
    want = [1.27, -0.64, 0.32, 0.0]
    assert len(got) == 4 and all(close(g, w) for g, w in zip(got, want)), f"expected {want!r}, got {got!r}"


def test_max_error_of_the_example():
    """The worst weight in the example, 0.317, comes back as 0.32: an error of 0.003."""
    got = max_error(W, 8)
    assert close(got, 0.003), f"expected 0.003, got {got!r}"


def test_error_is_at_most_half_a_step():
    """The round trip never moves a weight by more than scale / 2."""
    for bits in (4, 8):
        _, scale = quantise(MIXED, bits)
        err = max_error(MIXED, bits)
        assert err <= scale / 2 + 1e-12, f"{bits} bits: error {err!r} is more than half a step ({scale / 2!r})"
        assert err > 0, f"{bits} bits: these weights cannot all be stored exactly, yet the error was {err!r}"


def test_fewer_bits_means_more_error():
    """The same weights lose more at 4 bits than at 8 bits."""
    e8 = max_error(SMALL, 8)
    e4 = max_error(SMALL, 4)
    assert e4 > e8, f"expected the 4-bit error ({e4!r}) to be larger than the 8-bit error ({e8!r})"
    assert close(e4, 0.3 * 0.02 / 7, 1e-9), f"expected a 4-bit error of about 0.000857 on SMALL (0.3 of a step), got {e4!r}"


def test_one_outlier_flattens_a_whole_tensor():
    """With one scale for everything, a single large weight rounds all the small ones to zero at 4 bits."""
    ints, scale = quantise(MIXED, 4)
    assert close(scale, 4.0 / 7), f"expected scale 4 / 7, got {scale!r}"
    assert ints == [0] * 8 + [7] + [0] * 7, f"every small weight should round to 0 beside the outlier, got {ints!r}"


def test_blocks_get_their_own_scale():
    """Quantising in blocks of 8 keeps the outlier's damage inside its own block."""
    blocks = quantise_blocks(MIXED, 4, 8)
    assert len(blocks) == 2, f"16 weights in blocks of 8 give 2 blocks, got {len(blocks)}"
    (first_ints, first_scale), (second_ints, second_scale) = blocks
    assert close(first_scale, 0.02 / 7), f"the first block's scale comes from its own largest weight, 0.02; got {first_scale!r}"
    assert first_ints == [4, -7, 5, -2, 7, -4, 3, -6], f"expected [4, -7, 5, -2, 7, -4, 3, -6], got {first_ints!r}"
    assert close(second_scale, 4.0 / 7) and second_ints == [7, 0, 0, 0, 0, 0, 0, 0], (
        f"the second block still holds the outlier, got ({second_ints!r}, {second_scale!r})"
    )


def test_last_block_may_be_short():
    """Ten weights in blocks of 4 give blocks of 4, 4 and 2."""
    blocks = quantise_blocks([0.1 * (i + 1) for i in range(10)], 8, 4)
    sizes = [len(ints) for ints, _ in blocks]
    assert sizes == [4, 4, 2], f"expected block sizes [4, 4, 2], got {sizes!r}"
    assert blocks[2][0] == [114, 127], f"the last block [0.9, 1.0] at 8 bits is [114, 127], got {blocks[2][0]!r}"
