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
    return [sum(wi * xi for wi, xi in zip(row, x)) + bj for row, bj in zip(w, b)]


def relu(z: list[float]) -> list[float]:
    """Negative numbers become 0.0."""
    return [max(0.0, v) for v in z]


def softmax(z: list[float]) -> list[float]:
    """Positive numbers that add up to 1. Subtract max(z) before exp()."""
    top = max(z)
    exps = [math.exp(v - top) for v in z]
    total = sum(exps)
    return [e / total for e in exps]


def predict(model: dict, features: list[float]) -> Prediction:
    """Standardise, run every layer, return the best label with its probability."""
    x = [(f - m) / s for f, m, s in zip(features, model["mean"], model["std"])]
    for layer in model["layers"]:
        z = dense(layer["w"], layer["b"], x)
        x = relu(z) if layer["act"] == "relu" else softmax(z)
    best = x.index(max(x))
    return Prediction(label=model["labels"][best], confidence=x[best], probs=x)
