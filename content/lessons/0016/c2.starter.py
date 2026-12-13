# Lesson 16, challenge 2: aggregate the judged report.
# Replace the NotImplementedError with your code. Keep the signature.
from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class GoldenItem:
    id: str
    question: str
    answerable: bool = True


@dataclass
class Response:
    answer: str
    abstained: bool


@dataclass
class Verdict:
    faithfulness: float  # supported claims / all claims
    relevant: bool       # does the answer address the question?


def judge_answers(
    items: list[GoldenItem],
    ask: Callable[[str], Response],
    judge: Callable[[str, str], Verdict],
) -> dict:
    """Ask every golden question, judge the answers that can be judged, and report six numbers."""
    raise NotImplementedError("loop over items, record abstentions, judge the rest, count ValueErrors")
