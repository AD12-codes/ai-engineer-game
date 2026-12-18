"""The forward pass in plain Python. No numpy: this is what the Rust server will copy."""
import math
from dataclasses import dataclass


@dataclass
class Prediction:
    label: str
    confidence: float
    probs: list[float]


def dense(w: list[list[float]], b: list[float], x: list[float]) -> list[float]:
    """One layer: for each row of w, weights times inputs, plus that row's bias."""
    raise NotImplementedError("write dense")


def relu(z: list[float]) -> list[float]:
    """Negative numbers become 0.0."""
    raise NotImplementedError("write relu")


def softmax(z: list[float]) -> list[float]:
    """Positive numbers that add up to 1. Subtract max(z) before exp()."""
    raise NotImplementedError("write softmax")


def predict(model: dict, features: list[float]) -> Prediction:
    """Standardise, run every layer, return the best label with its probability."""
    raise NotImplementedError("write predict")
