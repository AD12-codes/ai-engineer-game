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
    if pred.label == row["label"]:
        return "ok"
    if row["features"][FACE_SEEN] == 0.0 and row["label"] != "absent":
        return "landmarks_failed"
    if hand is not None and hand != row["label"]:
        return "teacher_wrong"
    if max(abs(z) for z in z_scores(model, row["features"])) > FAR:
        return "not_in_training_data"
    top_two = sorted(pred.probs, reverse=True)[:2]
    if top_two[0] - top_two[1] < CLOSE or teacher_confidence == "low":
        return "borderline_pose"
    return "geometry_gap"


def count_groups(categories: list[str]) -> list[tuple[str, int]]:
    """(category, count) for the wrong frames, biggest first, equal counts by name."""
    counts = Counter(c for c in categories if c != "ok")
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))
