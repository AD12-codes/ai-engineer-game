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
    faithful, relevant, errors = [], [], 0
    abstained = {True: [], False: []}  # keyed by item.answerable
    for item in items:
        response = ask(item.question)
        abstained[item.answerable].append(response.abstained)
        if response.abstained or not item.answerable:
            continue
        try:
            verdict = judge(item.question, response.answer)
        except ValueError:
            errors += 1
            continue
        faithful.append(verdict.faithfulness)
        relevant.append(verdict.relevant)

    def mean(values: list) -> float | None:
        return round(sum(values) / len(values), 3) if values else None

    return {
        "faithfulness": mean(faithful),
        "answer_relevance": mean(relevant),
        "judged": len(faithful),
        "judge_errors": errors,
        "abstained_when_answerable": mean(abstained[True]),
        "abstained_when_unanswerable": mean(abstained[False]),
    }
