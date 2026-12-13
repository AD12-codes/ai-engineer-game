"""Lesson 30, challenge 2: deterministic checks and the summary line of an eval run.

Write check, summarise and exit_code.
"""
import statistics


def check(result: dict, checks: dict) -> list[str]:
    """One short string per failed check, in the brief's order. [] means the task passed."""
    raise NotImplementedError("work out which tools were called and which succeeded, then test each wanted check")


def summarise(rows: list[dict], price_in_per_1k: float = 0.0, price_out_per_1k: float = 0.0) -> dict:
    """Pass rate, p50 and p95 latency in ms, token totals and cost for a list of task rows."""
    raise NotImplementedError("count passes, sort the latencies, add up the tokens")


def exit_code(rows: list[dict], min_pass_rate: float) -> int:
    """1 if the pass rate is below min_pass_rate, otherwise 0."""
    raise NotImplementedError("compare passed / tasks with the threshold")
