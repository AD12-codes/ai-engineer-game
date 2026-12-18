"""Split frames into train, val and test by whole sessions."""
import random


def split_sessions(sessions: list[str], seed: int = 42, n_val: int = 1, n_test: int = 1) -> dict[str, list[str]]:
    """Whole sessions go to one part. Same seed, same answer.

    Sort the unique names, shuffle with random.Random(seed).shuffle(names),
    then: first n_test names are test, next n_val are val, the rest are train.
    Raise ValueError when train would be empty.
    """
    raise NotImplementedError("write split_sessions")


def check_no_leak(parts: dict[str, list[dict]]) -> None:
    """Raise ValueError naming the sessions and the two parts if any session is in two parts."""
    raise NotImplementedError("write check_no_leak")


def split_rows(rows: list[dict], seed: int = 42) -> dict[str, list[dict]]:
    """Split the rows by session, check the result for leaks, and return it."""
    raise NotImplementedError("write split_rows")
