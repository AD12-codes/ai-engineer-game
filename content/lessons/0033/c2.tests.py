import math

from challenge import prepare, standardise, train_stats

TRAIN = [[1.0, 10.0, 7.0], [3.0, 30.0, 7.0], [5.0, 20.0, 7.0], [7.0, 40.0, 7.0]]
VAL = [[9.0, 25.0, 7.0], [11.0, 25.0, 8.0]]


def close(got, want, tol=1e-9):
    return len(got) == len(want) and all(abs(g - w) <= tol for g, w in zip(got, want))


def test_mean_and_std_by_hand():
    """Two rows [1, 5] and [3, 5] give mean [2, 5] and std [1, 1]."""
    mean, std = train_stats([[1.0, 5.0], [3.0, 5.0]])
    assert close(mean, [2.0, 5.0]), f"expected mean [2.0, 5.0], got {mean}"
    assert close(std, [1.0, 1.0]), f"expected std [1.0, 1.0], got {std}"


def test_std_divides_by_the_number_of_rows():
    """The standard deviation is the population one, as numpy computes by default."""
    mean, std = train_stats(TRAIN)
    assert close(mean, [4.0, 25.0, 7.0]), f"expected mean [4.0, 25.0, 7.0], got {mean}"
    want = math.sqrt(5.0)  # squared differences 9, 1, 1, 9 over 4 rows
    assert abs(std[0] - want) < 1e-9, (
        f"expected std {want:.6f} for column 0, got {std[0]}. Divide by the number of rows, not by one less.")


def test_a_column_that_never_varies_gets_std_one():
    """A constant column would have std 0, so 1.0 is stored instead."""
    _, std = train_stats(TRAIN)
    assert std[2] == 1.0, f"column 2 is always 7.0: expected its std to be stored as 1.0, got {std[2]}"


def test_standardise_applies_the_numbers_it_is_given():
    """Each value becomes (value - mean) / std, and the input rows are not changed."""
    rows = [[1.0, 5.0], [3.0, 5.0]]
    got = standardise(rows, [2.0, 5.0], [1.0, 1.0])
    assert got == [[-1.0, 0.0], [1.0, 0.0]], f"expected [[-1.0, 0.0], [1.0, 0.0]], got {got}"
    assert rows == [[1.0, 5.0], [3.0, 5.0]], f"the input rows must not change, they are now {rows}"


def test_train_ends_up_centred():
    """After prepare, every varying train column has mean 0 and std 1."""
    out = prepare(TRAIN, VAL)
    for i in (0, 1):
        column = [row[i] for row in out["train"]]
        m = sum(column) / len(column)
        s = math.sqrt(sum((v - m) ** 2 for v in column) / len(column))
        assert abs(m) < 1e-9 and abs(s - 1.0) < 1e-9, f"train column {i}: expected mean 0 and std 1, got {m} and {s}"
    assert all(row[2] == 0.0 for row in out["train"]), "the constant column should become 0.0 on every train row"


def test_val_uses_the_train_statistics():
    """Val is standardised with train's mean and std, not with its own."""
    out = prepare(TRAIN, VAL)
    root5 = math.sqrt(5.0)
    want_first = [(9.0 - 4.0) / root5, (25.0 - 25.0) / math.sqrt(125.0), 0.0]
    assert close(out["val"][0], want_first), (
        f"expected the first val row to be {want_first}, got {out['val'][0]}. Use train's mean and std.")
    assert abs(out["val"][1][2] - 1.0) < 1e-9, (
        f"val value 8.0 in the constant column: expected (8 - 7) / 1.0 = 1.0, got {out['val'][1][2]}")


def test_prepare_returns_the_statistics_too():
    """The mean and std come back with the rows, because they are part of the model."""
    out = prepare(TRAIN, VAL)
    assert set(out) == {"train", "val", "mean", "std"}, f"expected keys train, val, mean and std, got {sorted(out)}"
    assert close(out["mean"], [4.0, 25.0, 7.0]), f"expected mean [4.0, 25.0, 7.0], got {out['mean']}"
    assert close(out["std"], [math.sqrt(5.0), math.sqrt(125.0), 1.0]), f"unexpected std {out['std']}"
