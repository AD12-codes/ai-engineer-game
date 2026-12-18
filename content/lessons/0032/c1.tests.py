import random

from challenge import check_no_leak, split_rows, split_sessions

SESSIONS = ["s01", "s02", "s03", "s04", "s05", "s06"]


def rows_for(sessions, per_session=3):
    return [{"id": f"{s}/{n:04d}", "session": s} for n in range(per_session) for s in sessions]


def test_every_session_lands_in_exactly_one_part():
    """Six sessions give one test session, one val session and four train sessions, with none lost."""
    got = split_sessions(SESSIONS)
    assert set(got) == {"train", "val", "test"}, f"expected keys train, val and test, got {sorted(got)}"
    sizes = (len(got["train"]), len(got["val"]), len(got["test"]))
    assert sizes == (4, 1, 1), f"expected 4 train, 1 val, 1 test sessions, got {sizes}"
    everything = got["train"] + got["val"] + got["test"]
    assert sorted(everything) == SESSIONS, f"every session must appear exactly once, got {sorted(everything)}"


def test_repeats_and_order_do_not_matter():
    """One name per frame, in any order, gives the same split as the tidy list of names."""
    messy = ["s04", "s01", "s06", "s01", "s03", "s02", "s05", "s04", "s04"]
    assert split_sessions(messy) == split_sessions(SESSIONS), (
        f"expected the same split for repeated, unordered names, got {split_sessions(messy)}")


def test_follows_the_recipe_in_the_brief():
    """Sorted names, random.Random(seed).shuffle, then test first, val next, train last."""
    for seed in (0, 7, 42):
        names = sorted(SESSIONS)
        random.Random(seed).shuffle(names)
        want = {"test": sorted(names[:1]), "val": sorted(names[1:3]), "train": sorted(names[3:])}
        got = split_sessions(SESSIONS, seed=seed, n_val=2, n_test=1)
        assert got == want, f"seed {seed}: expected {want}, got {got}"


def test_too_few_sessions_is_an_error():
    """Two sessions cannot fill train, val and test, so split_sessions raises ValueError."""
    try:
        got = split_sessions(["s01", "s02", "s01"])
    except ValueError:
        return
    assert False, f"expected ValueError for two sessions, got {got}"


def test_clean_parts_pass_the_check():
    """check_no_leak returns None when no session is shared."""
    parts = {"train": rows_for(["s01", "s02"]), "val": rows_for(["s03"]), "test": rows_for(["s04"])}
    assert check_no_leak(parts) is None, "expected None for parts that share no session"


def test_a_shared_session_raises_and_is_named():
    """A session in both train and val raises ValueError that names the session and both parts."""
    parts = {"train": rows_for(["s01", "s02"]), "val": rows_for(["s02"]), "test": rows_for(["s04"])}
    try:
        check_no_leak(parts)
    except ValueError as err:
        message = str(err)
        for word in ("s02", "train", "val"):
            assert word in message, f"the message should mention {word!r}, got {message!r}"
        return
    assert False, "expected ValueError: s02 is in both train and val"


def test_a_leak_between_val_and_test_is_caught_too():
    """All three pairs are compared, not only train against the others."""
    parts = {"train": rows_for(["s01"]), "val": rows_for(["s03"]), "test": rows_for(["s03", "s04"])}
    try:
        check_no_leak(parts)
    except ValueError as err:
        assert "s03" in str(err), f"the message should mention 's03', got {str(err)!r}"
        return
    assert False, "expected ValueError: s03 is in both val and test"


def test_split_rows_keeps_every_row_and_whole_sessions():
    """split_rows loses no row, keeps row order, and never cuts a session in two."""
    rows = rows_for(SESSIONS, per_session=4)
    got = split_rows(rows, seed=42)
    total = sum(len(part) for part in got.values())
    assert total == len(rows), f"expected {len(rows)} rows in total, got {total}"
    plan = split_sessions(SESSIONS, seed=42)
    for name in ("train", "val", "test"):
        want = [row for row in rows if row["session"] in plan[name]]
        assert got[name] == want, f"{name}: expected the rows of sessions {plan[name]} in their original order"
