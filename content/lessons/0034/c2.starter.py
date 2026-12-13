# Lesson 34, challenge 2: before and after, side by side.
# Replace each NotImplementedError with your code. Keep the names and signatures.
from collections import Counter


def compare(before: dict[str, str], after: dict[str, str]) -> list[tuple[str, int, int]]:
    """Rows of (category, count before, count after), largest 'before' first, then by name."""
    raise NotImplementedError("count the values of each dict, then build one row per category seen in either")


def movement(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    """Which ids were fixed, which broke and which are still wrong, each list sorted."""
    raise NotImplementedError("look at each id's category in both dicts and sort it into one of three lists")
