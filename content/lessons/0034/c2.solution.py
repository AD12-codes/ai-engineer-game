from collections import Counter


def compare(before: dict[str, str], after: dict[str, str]) -> list[tuple[str, int, int]]:
    """Rows of (category, count before, count after), largest 'before' first, then by name."""
    n_before = Counter(before.values())
    n_after = Counter(after.values())
    names = set(n_before) | set(n_after)
    rows = [(name, n_before[name], n_after[name]) for name in names]
    return sorted(rows, key=lambda row: (-row[1], row[0]))


def movement(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    """Which ids were fixed, which broke and which are still wrong, each list sorted."""
    moved: dict[str, list[str]] = {"fixed": [], "broken": [], "still_wrong": []}
    for id_ in sorted(before):
        was_ok = before[id_] == "ok"
        is_ok = after[id_] == "ok"
        if not was_ok and is_ok:
            moved["fixed"].append(id_)
        elif was_ok and not is_ok:
            moved["broken"].append(id_)
        elif not was_ok and not is_ok:
            moved["still_wrong"].append(id_)
    return moved
