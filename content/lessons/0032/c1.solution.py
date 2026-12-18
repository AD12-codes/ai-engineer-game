"""Split frames into train, val and test by whole sessions."""
import random


def split_sessions(sessions: list[str], seed: int = 42, n_val: int = 1, n_test: int = 1) -> dict[str, list[str]]:
    """Whole sessions go to one part. Same seed, same answer."""
    names = sorted(set(sessions))
    if len(names) < n_val + n_test + 1:
        raise ValueError(f"need at least {n_val + n_test + 1} sessions, got {len(names)}")
    random.Random(seed).shuffle(names)
    return {
        "test": sorted(names[:n_test]),
        "val": sorted(names[n_test:n_test + n_val]),
        "train": sorted(names[n_test + n_val:]),
    }


def check_no_leak(parts: dict[str, list[dict]]) -> None:
    """Raise ValueError naming the sessions and the two parts if any session is in two parts."""
    seen = {name: {row["session"] for row in rows} for name, rows in parts.items()}
    for a, b in [("train", "val"), ("train", "test"), ("val", "test")]:
        shared = seen[a] & seen[b]
        if shared:
            raise ValueError(f"leak: sessions {sorted(shared)} are in both {a} and {b}")


def split_rows(rows: list[dict], seed: int = 42) -> dict[str, list[dict]]:
    """Split the rows by session, check the result for leaks, and return it."""
    plan = split_sessions([row["session"] for row in rows], seed)
    parts = {name: [row for row in rows if row["session"] in names] for name, names in plan.items()}
    check_no_leak(parts)
    return parts
