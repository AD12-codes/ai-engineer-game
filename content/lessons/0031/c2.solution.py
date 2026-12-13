def pass_rate(rows: list[dict]) -> float:
    """Passed rows divided by all rows. 0.0 when there are no rows."""
    if not rows:
        return 0.0
    return sum(1 for row in rows if row["passed"]) / len(rows)


def regressions(baseline: list[dict], current: list[dict]) -> list[str]:
    """Ids that passed in the baseline and do not pass now, sorted."""
    passing_now = {row["id"] for row in current if row["passed"]}
    return sorted(row["id"] for row in baseline if row["passed"] and row["id"] not in passing_now)


def gate(rows: list[dict], min_pass_rate: float) -> tuple[int, list[str]]:
    """Return (exit code, report lines). 0 means the build may go green."""
    if not rows:
        return 1, ["no tasks ran"]
    lines = []
    for row in rows:
        if row["passed"]:
            lines.append(f"{row['id']}  pass")
        else:
            lines.append(f"{row['id']}  FAIL  {'; '.join(row['failures'])}")
    passed = sum(1 for row in rows if row["passed"])
    rate = pass_rate(rows)
    lines.append(f"passed {passed}/{len(rows)} = {rate:.3f} (min {min_pass_rate:.3f})")
    return (0 if rate >= min_pass_rate else 1), lines
