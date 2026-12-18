from challenge import compare, safe_to_ship, weight_bytes

GOLD = ["away", "away", "down", "down"]
BEFORE = ["away", "down", "down", "down"]
AFTER = ["away", "away", "down", "away"]


def mlp(inputs=12, hidden=16, outputs=5):
    return {"layers": [
        {"w": [[0.1] * inputs for _ in range(hidden)], "b": [0.0] * hidden, "act": "relu"},
        {"w": [[0.1] * hidden for _ in range(outputs)], "b": [0.0] * outputs, "act": "softmax"},
    ]}


def test_identical_predictions_change_nothing():
    """The same predictions before and after give a drop of 0 and no changed labels."""
    got = compare(GOLD, BEFORE, BEFORE)
    assert set(got) == {"accuracy_before", "accuracy_after", "drop", "changed"}, f"unexpected keys {sorted(got)}"
    assert got["accuracy_before"] == 0.75 and got["accuracy_after"] == 0.75, f"expected both accuracies 0.75, got {got}"
    assert got["drop"] == 0.0 and got["changed"] == 0, f"expected drop 0.0 and changed 0, got {got}"


def test_labels_can_change_while_accuracy_stays():
    """One answer fixed and one broken: accuracy is equal, but two labels changed."""
    got = compare(GOLD, BEFORE, AFTER)
    assert got["drop"] == 0.0, f"3 of 4 right both times: expected drop 0.0, got {got['drop']}"
    assert got["changed"] == 2, f"frames 1 and 3 differ between before and after: expected changed 2, got {got['changed']}"


def test_a_real_drop_is_measured():
    """Losing one of four correct answers is a drop of 0.25."""
    got = compare(GOLD, GOLD, ["away", "away", "down", "absent"])
    assert got["accuracy_before"] == 1.0, f"expected accuracy_before 1.0, got {got['accuracy_before']}"
    assert abs(got["drop"] - 0.25) < 1e-9, f"expected drop 0.25, got {got['drop']}"
    assert got["changed"] == 1, f"expected changed 1, got {got['changed']}"


def test_a_lucky_gain_is_a_negative_drop():
    """When the changed model scores higher, drop is below zero."""
    got = compare(GOLD, BEFORE, GOLD)
    assert abs(got["drop"] + 0.25) < 1e-9, f"0.75 before and 1.0 after: expected drop -0.25, got {got['drop']}"


def test_lists_must_line_up():
    """Lists of different lengths, or empty lists, raise ValueError."""
    for name, args in [("a short 'after' list", (GOLD, BEFORE, AFTER[:3])),
                       ("a short 'before' list", (GOLD, BEFORE[:3], AFTER)),
                       ("empty lists", ([], [], []))]:
        try:
            got = compare(*args)
        except ValueError:
            continue
        except ZeroDivisionError:
            assert False, f"{name}: expected ValueError, got ZeroDivisionError"
        assert False, f"{name}: expected ValueError, got {got}"


def test_safe_to_ship_uses_the_drop():
    """A drop within max_drop ships, a larger one does not, and a gain always ships."""
    gold = ["away"] * 200
    before = ["away"] * 200
    one_lost = ["down"] + ["away"] * 199      # drop 0.005
    four_lost = ["down"] * 4 + ["away"] * 196  # drop 0.02
    assert safe_to_ship(gold, before, before) is True, "no change at all: expected True"
    assert safe_to_ship(gold, before, one_lost) is True, "a drop of 0.005 is within 0.01: expected True"
    assert safe_to_ship(gold, before, four_lost) is False, "a drop of 0.02 is above 0.01: expected False"
    assert safe_to_ship(gold, before, four_lost, max_drop=0.05) is True, "a drop of 0.02 with max_drop 0.05: expected True"
    assert safe_to_ship(gold, four_lost, before) is True, "the changed model is better: expected True"


def test_weight_bytes_for_mirror():
    """The 12-16-5 model has 272 weights: 1088 bytes as float32 and 272 as int8."""
    model = mlp()
    assert weight_bytes(model, 32) == 1088, f"272 weights at 32 bits: expected 1088, got {weight_bytes(model, 32)}"
    assert weight_bytes(model, 8) == 272, f"272 weights at 8 bits: expected 272, got {weight_bytes(model, 8)}"
    assert weight_bytes(model, 4) == 136, f"272 weights at 4 bits: expected 136, got {weight_bytes(model, 4)}"


def test_weight_bytes_rounds_up():
    """Nine weights at 4 bits are 36 bits, which need 5 whole bytes."""
    model = {"layers": [{"w": [[0.1, 0.2, 0.3]] * 3, "b": [0.0] * 3, "act": "softmax"}]}
    got = weight_bytes(model, 4)
    assert got == 5 and type(got) is int, f"36 bits need 5 bytes as an int: got {got!r}"
