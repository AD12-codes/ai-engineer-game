import copy

from challenge import delta, forward, lora_params, matvec, merge, trainable_fraction

W2 = [[1.0, 0.0], [0.0, 1.0]]
A1 = [[1.0, 2.0]]
B1 = [[3.0], [0.0]]

# d_out = 3, d_in = 4, r = 2
W = [[0.5, -1.0, 2.0, 0.0], [1.5, 0.25, -0.5, 1.0], [0.0, 3.0, 1.0, -2.0]]
A = [[1.0, 0.0, -1.0, 2.0], [0.5, 1.0, 0.0, -1.0]]
B = [[2.0, 0.0], [-1.0, 4.0], [0.5, 0.5]]


def close_matrix(got, want):
    return (
        isinstance(got, list) and len(got) == len(want)
        and all(len(g) == len(w) and all(abs(a - b) < 1e-9 for a, b in zip(g, w)) for g, w in zip(got, want))
    )


def close_vector(got, want):
    return isinstance(got, list) and len(got) == len(want) and all(abs(a - b) < 1e-9 for a, b in zip(got, want))


def test_lora_params_for_the_lesson_matrix():
    """A rank-16 adapter on a 1536 x 1536 matrix has 49,152 trainable weights."""
    got = lora_params(1536, 1536, 16)
    assert got == 49152, f"expected 16 * (1536 + 1536) = 49152, got {got!r}"


def test_lora_params_grows_linearly_with_rank():
    """Doubling the rank doubles the adapter, and a non-square matrix uses d_in + d_out."""
    got = [lora_params(1536, 1536, r) for r in (4, 8, 16, 64)]
    assert got == [12288, 24576, 49152, 196608], f"expected [12288, 24576, 49152, 196608], got {got!r}"
    wide = lora_params(8960, 1536, 16)
    assert wide == 167936, f"for 8960 x 1536 at rank 16 expected 16 * (1536 + 8960) = 167936, got {wide!r}"


def test_trainable_fraction_of_one_matrix():
    """For one 1536 x 1536 matrix at rank 16 the adapter is about 2.1% of the matrix."""
    got = trainable_fraction([(1536, 1536)], 16)
    assert abs(got - 49152 / 2359296) < 1e-12, f"expected 49152 / 2359296 = 0.0208..., got {got!r}"


def test_trainable_fraction_sums_before_dividing():
    """With several target matrices, add up all adapter weights and all full weights, then divide once."""
    shapes = [(1536, 1536), (8960, 1536), (1536, 8960)]
    got = trainable_fraction(shapes, 8)
    want = (24576 + 83968 + 83968) / (2359296 + 13762560 + 13762560)
    assert abs(got - want) < 1e-12, f"expected {want!r}, got {got!r}. Do not average the three separate fractions."


def test_delta_is_scaled_b_times_a():
    """delta is (alpha / r) times B·A, with r read from the number of rows of A."""
    got = delta(A1, B1, 2)
    assert close_matrix(got, [[6.0, 12.0], [0.0, 0.0]]), f"expected [[6.0, 12.0], [0.0, 0.0]], got {got!r}"
    got = delta(A, B, 1)
    want = [[1.0, 0.0, -1.0, 2.0], [0.5, 2.0, 0.5, -3.0], [0.375, 0.25, -0.25, 0.25]]
    assert close_matrix(got, want), f"with r = 2 and alpha = 1 the scale is 0.5; expected {want!r}, got {got!r}"


def test_delta_has_the_shape_of_w():
    """B·A is d_out x d_in, the same shape as W, whatever the rank."""
    got = delta(A, B, 4)
    shape = (len(got), len(got[0]))
    assert shape == (3, 4), f"expected a 3 x 4 matrix like W, got shape {shape!r}. Is it matmul(B, A), not matmul(A, B)?"


def test_merge_adds_the_update_and_leaves_w_alone():
    """merge returns a new matrix W + delta and does not change W."""
    before = copy.deepcopy(W2)
    got = merge(W2, A1, B1, 2)
    assert close_matrix(got, [[7.0, 12.0], [0.0, 1.0]]), f"expected [[7.0, 12.0], [0.0, 1.0]], got {got!r}"
    assert W2 == before, "W was changed in place; merge must build a new matrix"
    assert got is not W2, "merge must return a new list, not W itself"


def test_zero_b_means_the_base_model():
    """With B all zeros, as at the start of training, the merged matrix equals W and forward equals W·x."""
    zero_b = [[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]]
    x = [1.0, -2.0, 0.5, 3.0]
    merged = merge(W, A, zero_b, 32)
    assert close_matrix(merged, W), f"B = 0 gives a zero update, expected W back, got {merged!r}"
    out = forward(W, A, zero_b, 32, x)
    assert close_vector(out, matvec(W, x)), f"expected the base output {matvec(W, x)!r}, got {out!r}"


def test_forward_small_example():
    """forward on the 2 x 2 example gives [19, 1]."""
    got = forward(W2, A1, B1, 2, [1.0, 1.0])
    assert close_vector(got, [19.0, 1.0]), f"expected [19.0, 1.0] (base [1, 1] plus 2 * [9, 0]), got {got!r}"


def test_forward_agrees_with_merge():
    """The two-path forward and the merged matrix give the same output for the same input."""
    for alpha in (1, 4, 32):
        for x in ([1.0, 0.0, 0.0, 0.0], [1.0, -2.0, 0.5, 3.0], [0.25, 0.25, 0.25, 0.25]):
            two_paths = forward(W, A, B, alpha, x)
            merged = matvec(merge(W, A, B, alpha), x)
            assert close_vector(two_paths, merged), (
                f"alpha={alpha}, x={x!r}: forward gave {two_paths!r} but the merged matrix gives {merged!r}"
            )


def test_alpha_scales_the_update_only():
    """Doubling alpha doubles the update and leaves the base part alone."""
    one = delta(A, B, 16)
    two = delta(A, B, 32)
    assert close_matrix(two, [[2 * v for v in row] for row in one]), "delta at alpha 32 must be twice delta at alpha 16"
    x = [1.0, -2.0, 0.5, 3.0]
    base = matvec(W, x)
    out16 = [o - b for o, b in zip(forward(W, A, B, 16, x), base)]
    out32 = [o - b for o, b in zip(forward(W, A, B, 32, x), base)]
    assert close_vector(out32, [2 * v for v in out16]), "the adapter's share of the output must double when alpha doubles"
