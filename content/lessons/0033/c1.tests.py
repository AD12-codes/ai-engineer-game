import math

from challenge import Prediction, dense, predict, relu, softmax

ONE_LAYER = {
    "labels": ["focused", "away"],
    "mean": [0.0, 0.0], "std": [1.0, 1.0],
    "layers": [{"w": [[1.0, 0.0], [0.0, 1.0]], "b": [0.0, 0.0], "act": "softmax"}],
}

# Hidden unit 0 fires when x is above zero, unit 1 when it is below: together they measure |x|.
TWO_LAYERS = {
    "labels": ["centre", "turned"],
    "mean": [0.0], "std": [1.0],
    "layers": [
        {"w": [[1.0], [-1.0]], "b": [0.0, 0.0], "act": "relu"},
        {"w": [[-1.0, -1.0], [1.0, 1.0]], "b": [1.0, -1.0], "act": "softmax"},
    ],
}


def close(got, want, tol=1e-9):
    return len(got) == len(want) and all(abs(g - w) <= tol for g, w in zip(got, want))


def test_dense_by_hand():
    """Two inputs and three outputs, worked out on paper."""
    got = dense([[1.0, 2.0], [0.5, -1.0], [-1.0, 0.0]], [0.0, 0.1, 0.2], [2.0, 1.0])
    assert close(got, [4.0, 0.1, -1.8]), f"expected [4.0, 0.1, -1.8], got {got}"


def test_relu_removes_negatives():
    """relu keeps positive numbers and turns negative ones into 0.0."""
    got = relu([4.0, 0.1, -1.8, 0.0])
    assert close(got, [4.0, 0.1, 0.0, 0.0]), f"expected [4.0, 0.1, 0.0, 0.0], got {got}"


def test_softmax_is_a_probability_list():
    """softmax output is positive, adds up to 1 and keeps the order of its input."""
    got = softmax([2.0, 1.0, 0.0])
    want = [math.exp(2) / (math.exp(2) + math.e + 1), math.e / (math.exp(2) + math.e + 1), 1 / (math.exp(2) + math.e + 1)]
    assert close(got, want), f"expected {want}, got {got}"
    assert abs(sum(got) - 1.0) < 1e-12, f"expected the values to add up to 1, got {sum(got)}"
    assert close(softmax([0.0, 0.0]), [0.5, 0.5]), f"softmax([0.0, 0.0]) should be [0.5, 0.5], got {softmax([0.0, 0.0])}"


def test_softmax_survives_large_numbers():
    """softmax([1000.0, 1000.0]) is [0.5, 0.5], not an OverflowError."""
    try:
        got = softmax([1000.0, 1000.0])
    except OverflowError:
        assert False, "math.exp(1000) overflows. Subtract max(z) from every value before exp()."
    assert close(got, [0.5, 0.5]), f"expected [0.5, 0.5], got {got}"


def test_predict_one_layer():
    """With one softmax layer, the larger input wins and the result is a Prediction."""
    got = predict(ONE_LAYER, [0.0, 2.0])
    assert isinstance(got, Prediction), f"expected a Prediction, got {type(got).__name__}"
    assert got.label == "away", f"expected 'away', got {got.label!r}"
    want = 1 / (1 + math.exp(-2))
    assert abs(got.confidence - want) < 1e-9, f"expected confidence {want:.6f}, got {got.confidence}"
    assert close(got.probs, [1 - want, want]), f"expected probs {[1 - want, want]}, got {got.probs}"


def test_predict_standardises_first():
    """The model's mean and std are applied to the features before the first layer."""
    model = dict(ONE_LAYER, mean=[10.0, 0.0], std=[2.0, 1.0])
    got = predict(model, [16.0, 1.0])  # standardised: [3.0, 1.0]
    want = 1 / (1 + math.exp(-2))
    assert got.label == "focused", f"(16 - 10) / 2 = 3 beats 1, expected 'focused', got {got.label!r}"
    assert abs(got.confidence - want) < 1e-9, f"expected confidence {want:.6f}, got {got.confidence}"


def test_predict_two_layers_with_relu():
    """A hidden relu layer lets the model say 'turned' for a large input in either direction."""
    got = [predict(TWO_LAYERS, [x]).label for x in (-3.0, 0.2, 3.0)]
    assert got == ["turned", "centre", "turned"], f"expected ['turned', 'centre', 'turned'], got {got}"
    p = predict(TWO_LAYERS, [3.0])
    want = 1 / (1 + math.exp(-4))  # outputs are -2 and 2
    assert abs(p.confidence - want) < 1e-9, f"expected confidence {want:.6f}, got {p.confidence}"


def test_a_tie_goes_to_the_first_label():
    """Equal probabilities give the first label, the same rule the Rust version must follow."""
    got = predict(ONE_LAYER, [1.0, 1.0])
    assert got.label == "focused", f"expected the first label 'focused' on a tie, got {got.label!r}"
    assert abs(got.confidence - 0.5) < 1e-9, f"expected confidence 0.5, got {got.confidence}"
