"""Put every wrong frame in one category, then count the groups."""
from collections import Counter
from dataclasses import dataclass

FACE_SEEN = 11  # index of the face_seen feature
FAR = 3.0       # standard deviations from the training mean
CLOSE = 0.2     # gap between the two highest probabilities


@dataclass
class Prediction:
    label: str
    confidence: float
    probs: list[float]


def z_scores(model: dict, features: list[float]) -> list[float]:
    """How many training standard deviations each feature is from the training mean."""
    return [(f - m) / s for f, m, s in zip(features, model["mean"], model["std"])]


def category(row: dict, pred: Prediction, model: dict, hand: str | None, teacher_confidence: str) -> str:
    """One category per frame: "ok", or the first rule in the brief that applies."""
    raise NotImplementedError("write category")


def count_groups(categories: list[str]) -> list[tuple[str, int]]:
    """(category, count) for the wrong frames, biggest first, equal counts by name."""
    raise NotImplementedError("write count_groups")
