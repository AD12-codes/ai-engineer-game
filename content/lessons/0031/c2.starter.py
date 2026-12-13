# Lesson 31, challenge 2: the CI gate.
# Replace each NotImplementedError with your code. Keep the names and signatures.


def pass_rate(rows: list[dict]) -> float:
    """Passed rows divided by all rows. 0.0 when there are no rows."""
    raise NotImplementedError("count the rows whose 'passed' is true and divide by len(rows)")


def regressions(baseline: list[dict], current: list[dict]) -> list[str]:
    """Ids that passed in the baseline and do not pass now, sorted."""
    raise NotImplementedError("collect the ids that pass now, then keep baseline passes that are not among them")


def gate(rows: list[dict], min_pass_rate: float) -> tuple[int, list[str]]:
    """Return (exit code, report lines). 0 means the build may go green."""
    raise NotImplementedError("one line per row, a summary line, and 0 or 1")
