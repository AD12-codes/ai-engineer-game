"""Lesson 38, challenge 2: make a load-test row, then read two of them."""


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: the value at rank round(p / 100 * n), ranks from 1."""
    ordered = sorted(values)
    rank = max(1, round(p / 100 * len(ordered)))
    return ordered[rank - 1]


def summarise(sent_ms: list[float], replies: list[tuple[int, float]]) -> dict:
    """sent, answered, dropped, drop_rate, p50_ms, p95_ms for one run."""
    trips = [arrived - sent_ms[seq - 1] for seq, arrived in replies]
    sent = len(sent_ms)
    dropped = sent - len(replies)
    return {
        "sent": sent,
        "answered": len(replies),
        "dropped": dropped,
        "drop_rate": dropped / sent if sent else 0.0,
        "p50_ms": percentile(trips, 50) if trips else 0.0,
        "p95_ms": percentile(trips, 95) if trips else 0.0,
    }


def diagnose(camera: dict, loaded: dict) -> str:
    """'queueing', 'dropping' or 'healthy', from a camera-speed row and a loaded row."""
    if loaded["p95_ms"] > 3 * camera["p95_ms"]:
        return "queueing"  # answers are getting old
    if loaded["drop_rate"] > 0.01:
        return "dropping"  # frames are shed, answers stay fresh
    return "healthy"
