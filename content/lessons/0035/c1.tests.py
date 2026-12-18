import random

from challenge import dequantise_layer, quantise_layer, worst_error


def layer(rows=16, columns=12, seed=3):
    rng = random.Random(seed)
    return [[rng.uniform(-1.4, 1.4) for _ in range(columns)] for _ in range(rows)]


def test_the_example_from_the_brief():
    """[[0.5, -1.27, 0.003]] becomes [[50, -127, 0]] with a scale of 0.01."""
    w_q, scale = quantise_layer([[0.5, -1.27, 0.003]])
    assert w_q == [[50, -127, 0]], f"expected [[50, -127, 0]], got {w_q}"
    assert abs(scale - 0.01) < 1e-12, f"expected scale 1.27 / 127 = 0.01, got {scale}"


def test_stored_numbers_are_whole_and_in_range():
    """Every stored value is a Python int between -127 and 127, in the same shape as the layer."""
    w = layer()
    w_q, _ = quantise_layer(w)
    assert len(w_q) == 16 and all(len(row) == 12 for row in w_q), "expected the same shape as the layer, 16 rows of 12"
    flat = [q for row in w_q for q in row]
    assert all(type(q) is int for q in flat), f"expected ints, got a {type(flat[0]).__name__}. Use round()."
    assert max(abs(q) for q in flat) == 127, f"the largest weight should land on 127 or -127, got {max(abs(q) for q in flat)}"


def test_one_scale_for_the_whole_layer():
    """The scale comes from the largest absolute weight anywhere in the layer, not per row."""
    w_q, scale = quantise_layer([[0.1, -0.2], [2.54, 0.0]])
    assert abs(scale - 0.02) < 1e-12, f"largest weight 2.54: expected scale 0.02, got {scale}"
    assert w_q == [[5, -10], [127, 0]], f"expected [[5, -10], [127, 0]], got {w_q}"


def test_dequantise_multiplies_back():
    """dequantise_layer returns each stored number times the scale."""
    got = dequantise_layer([[50, -127, 0]], 0.01)
    want = [[0.5, -1.27, 0.0]]
    assert all(abs(g - w) < 1e-12 for g, w in zip(got[0], want[0])), f"expected {want}, got {got}"


def test_an_all_zero_layer_does_not_divide_by_zero():
    """A layer of zeros gives zeros and a scale of 1.0."""
    try:
        w_q, scale = quantise_layer([[0.0, 0.0], [0.0, 0.0]])
    except ZeroDivisionError:
        assert False, "an all-zero layer divided by zero. Use a scale of 1.0 when the largest weight is 0."
    assert w_q == [[0, 0], [0, 0]] and scale == 1.0, f"expected zeros and scale 1.0, got {w_q} and {scale}"


def test_fewer_bits_means_fewer_steps():
    """With 4 bits there are 7 steps each side of zero."""
    w_q, scale = quantise_layer([[0.7, -0.35, 0.04]], bits=4)
    assert abs(scale - 0.1) < 1e-12, f"largest weight 0.7 over 7 levels: expected scale 0.1, got {scale}"
    assert w_q == [[7, -4, 0]] or w_q == [[7, -3, 0]], f"expected [[7, -4, 0]] (or -3 by float rounding), got {w_q}"


def test_every_weight_comes_back_within_half_a_step():
    """On a 16 by 12 layer the round trip moves no weight by more than scale / 2."""
    w = layer()
    w_q, scale = quantise_layer(w)
    back = dequantise_layer(w_q, scale)
    worst = max(abs(a - b) for ra, rb in zip(w, back) for a, b in zip(ra, rb))
    assert worst <= scale / 2 + 1e-12, f"worst error {worst} is above the bound {scale / 2}"
    assert worst > 0, "a layer of random floats cannot come back exactly; check that you really round"


def test_worst_error_reports_error_and_bound():
    """worst_error returns the largest round-trip error and scale / 2."""
    worst, bound = worst_error([[0.5, -1.27, 0.003]])
    assert abs(worst - 0.003) < 1e-9, f"0.003 becomes 0: expected a worst error of 0.003, got {worst}"
    assert abs(bound - 0.005) < 1e-12, f"expected the bound 0.01 / 2 = 0.005, got {bound}"
    worst4, bound4 = worst_error(layer(), bits=4)
    worst8, bound8 = worst_error(layer(), bits=8)
    assert worst4 <= bound4 + 1e-12 and worst8 <= bound8 + 1e-12, "the worst error must stay within the bound"
    assert bound4 > bound8 * 10, f"4 bits has much bigger steps than 8: got bounds {bound4} and {bound8}"
