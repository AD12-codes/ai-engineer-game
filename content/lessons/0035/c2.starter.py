"""Compare a model before and after a change, on the same frames."""
import math


def compare(gold: list[str], before: list[str], after: list[str]) -> dict:
    """{"accuracy_before", "accuracy_after", "drop", "changed"} for the same frames."""
    raise NotImplementedError("write compare")


def safe_to_ship(gold: list[str], before: list[str], after: list[str], max_drop: float = 0.01) -> bool:
    """True when accuracy fell by at most max_drop."""
    raise NotImplementedError("write safe_to_ship")


def weight_bytes(model: dict, bits: int) -> int:
    """Whole bytes needed to store every weight (not the biases) at this many bits each."""
    raise NotImplementedError("write weight_bytes")
