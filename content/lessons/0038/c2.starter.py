"""Lesson 38, challenge 2: predict a load test before you run it.

A model of triage/loadtest.py talking to tinyserve: N requests, at most
`concurrency` in the air (the client's semaphore), at most `slots` being
generated (the server's semaphore, MAX_CONCURRENT).
"""


def percentile(values: list[float], p: float) -> float:
    """GIVEN. Nearest-rank percentile, as in lessons 22 and 38."""
    ordered = sorted(values)
    rank = max(1, round(p / 100 * len(ordered)))
    return ordered[rank - 1]


def simulate(requests: int, concurrency: int, slots: int,
             answer_s: float, first_token_s: float) -> list[tuple[float, float, float]]:
    """One (seconds to first token, seconds in total, finished at) per request, in sending order."""
    raise NotImplementedError("track when each client lane and each server slot becomes free")


def summarise(results: list[tuple[float, float, float]], tokens_per_answer: int) -> dict:
    """The numbers the load test prints: wall, ttft_p50, ttft_p95, total_p50, total_p95, tokens_per_s, requests_per_s."""
    raise NotImplementedError("wall is the latest finish time; use percentile() for the rest")
