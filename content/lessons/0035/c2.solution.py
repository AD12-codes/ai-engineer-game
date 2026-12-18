"""Compare a model before and after a change, on the same frames."""
import math


def compare(gold: list[str], before: list[str], after: list[str]) -> dict:
    """{"accuracy_before", "accuracy_after", "drop", "changed"} for the same frames."""
    if not (len(gold) == len(before) == len(after)):
        raise ValueError(f"lengths differ: {len(gold)} gold, {len(before)} before, {len(after)} after")
    if not gold:
        raise ValueError("nothing to compare")
    accuracy_before = sum(g == p for g, p in zip(gold, before)) / len(gold)
    accuracy_after = sum(g == p for g, p in zip(gold, after)) / len(gold)
    return {
        "accuracy_before": accuracy_before,
        "accuracy_after": accuracy_after,
        "drop": accuracy_before - accuracy_after,
        "changed": sum(a != b for a, b in zip(before, after)),
    }


def safe_to_ship(gold: list[str], before: list[str], after: list[str], max_drop: float = 0.01) -> bool:
    """True when accuracy fell by at most max_drop."""
    return compare(gold, before, after)["drop"] <= max_drop


def weight_bytes(model: dict, bits: int) -> int:
    """Whole bytes needed to store every weight (not the biases) at this many bits each."""
    count = sum(len(row) for layer in model["layers"] for row in layer["w"])
    return math.ceil(count * bits / 8)
