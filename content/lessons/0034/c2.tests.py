from challenge import compare, movement

BEFORE = {"t1": "not_json", "t2": "ok", "t3": "intent: refund -> billing", "t4": "ok", "t5": "not_json"}
AFTER = {
    "t1": "ok", "t2": "priority: high -> medium", "t3": "intent: refund -> billing", "t4": "ok", "t5": "bad_schema",
}


def test_compare_counts_one_category():
    """With a single category on both sides, compare returns one row with both counts."""
    got = compare({"a": "ok", "b": "ok"}, {"a": "ok", "b": "ok"})
    assert got == [("ok", 2, 2)], f"expected [('ok', 2, 2)], got {got!r}"


def test_compare_fills_missing_sides_with_zero():
    """A category that appears on only one side gets a count of 0 on the other."""
    got = compare({"a": "not_json", "b": "not_json"}, {"a": "ok", "b": "bad_schema"})
    want = [("not_json", 2, 0), ("bad_schema", 0, 1), ("ok", 0, 1)]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_compare_the_brief_example():
    """Rows are sorted by the count before, largest first, and by name when those counts are equal."""
    got = compare(BEFORE, AFTER)
    want = [
        ("not_json", 2, 0),
        ("ok", 2, 2),
        ("intent: refund -> billing", 1, 1),
        ("bad_schema", 0, 1),
        ("priority: high -> medium", 0, 1),
    ]
    assert got == want, f"expected {want!r}, got {got!r}"
    assert all(isinstance(row, tuple) and len(row) == 3 for row in got), "each row must be a (name, before, after) tuple"


def test_compare_columns_add_up_to_the_row_count():
    """The before column and the after column each add up to the number of validation rows."""
    before = {f"t{i}": ["ok", "not_json", "bad_schema", "intent: refund -> billing"][i % 4] for i in range(25)}
    after = {f"t{i}": ["ok", "ok", "ok", "priority: high -> medium", "not_json"][i % 5] for i in range(25)}
    got = compare(before, after)
    assert sum(row[1] for row in got) == 25, f"the before counts must add up to 25, got {sum(row[1] for row in got)}"
    assert sum(row[2] for row in got) == 25, f"the after counts must add up to 25, got {sum(row[2] for row in got)}"
    assert got[0] == ("ok", 7, 15), f"expected the first row ('ok', 7, 15), got {got[0]!r}"


def test_movement_the_brief_example():
    """movement sorts ids into fixed, broken and still_wrong."""
    got = movement(BEFORE, AFTER)
    want = {"fixed": ["t1"], "broken": ["t2"], "still_wrong": ["t3", "t5"]}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_movement_always_has_three_keys():
    """When nothing changed, the three keys are still there with empty lists."""
    got = movement({"a": "ok", "b": "ok"}, {"a": "ok", "b": "ok"})
    want = {"fixed": [], "broken": [], "still_wrong": []}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_movement_lists_are_sorted():
    """Each list is sorted by id, whatever order the dicts were built in."""
    before = {"t9": "not_json", "t2": "bad_schema", "t5": "not_json", "t7": "ok", "t1": "ok"}
    after = {"t1": "not_json", "t7": "bad_schema", "t5": "ok", "t2": "ok", "t9": "ok"}
    got = movement(before, after)
    want = {"fixed": ["t2", "t5", "t9"], "broken": ["t1", "t7"], "still_wrong": []}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_a_changed_category_is_still_wrong():
    """A reply that moves from one error category to another is still wrong, not fixed."""
    got = movement({"a": "not_json"}, {"a": "intent: refund -> billing"})
    want = {"fixed": [], "broken": [], "still_wrong": ["a"]}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_a_net_gain_can_hide_regressions():
    """Going from 15 ok to 17 ok can mean six fixed and four broken; movement shows both."""
    before = {f"t{i:02d}": "ok" for i in range(15)}
    before.update({f"t{i:02d}": "not_json" for i in range(15, 25)})
    after = dict(before)
    for i in range(15, 21):
        after[f"t{i:02d}"] = "ok"
    for i in range(4):
        after[f"t{i:02d}"] = "intent: refund -> billing"
    rows = {name: (b, a) for name, b, a in compare(before, after)}
    assert rows["ok"] == (15, 17), f"expected ok to go from 15 to 17, got {rows.get('ok')!r}"
    got = movement(before, after)
    assert got["fixed"] == ["t15", "t16", "t17", "t18", "t19", "t20"], f"six replies were fixed, got {got['fixed']!r}"
    assert got["broken"] == ["t00", "t01", "t02", "t03"], f"four replies broke, got {got['broken']!r}"
    assert got["still_wrong"] == ["t21", "t22", "t23", "t24"], f"four are still wrong, got {got['still_wrong']!r}"
