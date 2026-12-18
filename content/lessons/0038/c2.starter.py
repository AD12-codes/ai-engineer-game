"""Lesson 38, challenge 2: make a load-test row, then read two of them."""


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: the value at rank round(p / 100 * n), ranks from 1."""
    raise NotImplementedError("sort, work out the rank, never below 1")


def summarise(sent_ms: list[float], replies: list[tuple[int, float]]) -> dict:
    """sent, answered, dropped, drop_rate, p50_ms, p95_ms for one run."""
    raise NotImplementedError("a round trip is arrived_ms minus sent_ms[seq - 1]")


def diagnose(camera: dict, loaded: dict) -> str:
    """'queueing', 'dropping' or 'healthy', from a camera-speed row and a loaded row."""
    raise NotImplementedError("p95 first, then the drop rate")
