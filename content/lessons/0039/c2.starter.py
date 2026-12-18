"""Lesson 39, challenge 2: route by confidence, then cost an hour three ways.

Prices are dollars per million tokens. One hour at 2 frames a second is 7,200 frames.
"""
from dataclasses import dataclass


@dataclass
class Prediction:
    label: str
    confidence: float


def route(prediction: Prediction, threshold: float = 0.6) -> str:
    """Who labels this frame: "student" when it is sure enough, "teacher" when it is not."""
    raise NotImplementedError("compare the confidence with the threshold; exactly at the threshold is sure enough")


def call_cost(input_tokens: int, output_tokens: int, input_price: float, output_price: float) -> float:
    """Dollars for one teacher call. Prices are dollars per million tokens."""
    raise NotImplementedError("tokens times price for each kind, added, divided by a million")


def compare(rows: list[dict], input_price: float, output_price: float,
            threshold: float = 0.6, frames_per_hour: int = 7200) -> dict:
    """One hour, three ways: teacher only, student only, routed.

    Each row: {"hand": str, "student": Prediction, "teacher": str, "input_tokens": int, "output_tokens": int}
    Returns {"teacher": {...}, "student": {...}, "routed": {...}}, each
    {"agreement": float, "teacher_calls": float, "cost": float}.
    """
    raise NotImplementedError("write one helper that scores a way of choosing who labels each row; call it three times")
