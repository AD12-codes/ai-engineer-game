"""Lesson 39, challenge 2: route by confidence, then cost an hour three ways."""
from dataclasses import dataclass


@dataclass
class Prediction:
    label: str
    confidence: float


def route(prediction: Prediction, threshold: float = 0.6) -> str:
    """Who labels this frame: "student" when it is sure enough, "teacher" when it is not."""
    return "student" if prediction.confidence >= threshold else "teacher"


def call_cost(input_tokens: int, output_tokens: int, input_price: float, output_price: float) -> float:
    """Dollars for one teacher call. Prices are dollars per million tokens."""
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


def summarise(rows: list[dict], who_labels, input_price: float, output_price: float,
              frames_per_hour: int) -> dict:
    """Score one way of labelling. who_labels(row) returns "student" or "teacher"."""
    agree = calls = 0
    dollars = 0.0
    for row in rows:
        if who_labels(row) == "student":
            agree += row["student"].label == row["hand"]
        else:
            agree += row["teacher"] == row["hand"]
            calls += 1
            dollars += call_cost(row["input_tokens"], row["output_tokens"], input_price, output_price)
    per_frame = frames_per_hour / len(rows)
    return {"agreement": agree / len(rows), "teacher_calls": calls * per_frame, "cost": dollars * per_frame}


def compare(rows: list[dict], input_price: float, output_price: float,
            threshold: float = 0.6, frames_per_hour: int = 7200) -> dict:
    """One hour, three ways: teacher only, student only, routed."""
    def score(who_labels):
        return summarise(rows, who_labels, input_price, output_price, frames_per_hour)

    return {
        "teacher": score(lambda row: "teacher"),
        "student": score(lambda row: "student"),
        "routed": score(lambda row: route(row["student"], threshold)),
    }
