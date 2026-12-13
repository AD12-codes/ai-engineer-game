"""Lesson 38, challenge 2: predict a load test before you run it."""


def percentile(values: list[float], p: float) -> float:
    """GIVEN. Nearest-rank percentile, as in lessons 22 and 38."""
    ordered = sorted(values)
    rank = max(1, round(p / 100 * len(ordered)))
    return ordered[rank - 1]


def simulate(requests: int, concurrency: int, slots: int,
             answer_s: float, first_token_s: float) -> list[tuple[float, float, float]]:
    """One (seconds to first token, seconds in total, finished at) per request, in sending order."""
    lanes = [0.0] * concurrency  # when each client lane can send its next request
    free = [0.0] * slots         # when each server slot finishes its current generation
    results = []
    for _ in range(requests):
        lane = lanes.index(min(lanes))
        sent = lanes[lane]
        slot = free.index(min(free))
        started = max(sent, free[slot])  # wait in the queue if every slot is busy
        finished = started + answer_s
        lanes[lane] = finished
        free[slot] = finished
        results.append((started + first_token_s - sent, finished - sent, finished))
    return results


def summarise(results: list[tuple[float, float, float]], tokens_per_answer: int) -> dict:
    """The numbers the load test prints."""
    ttft = [r[0] for r in results]
    total = [r[1] for r in results]
    wall = max(r[2] for r in results)
    return {
        "wall": wall,
        "ttft_p50": percentile(ttft, 50),
        "ttft_p95": percentile(ttft, 95),
        "total_p50": percentile(total, 50),
        "total_p95": percentile(total, 95),
        "tokens_per_s": len(results) * tokens_per_answer / wall,
        "requests_per_s": len(results) / wall,
    }
