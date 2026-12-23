# Lesson 43, challenge 1: read a guardrail's verdict and decide what the user sees.
# Replace each NotImplementedError with your code. Keep the signatures.
from dataclasses import dataclass

ABSTAIN = "I don't know based on the provided documents."


@dataclass(frozen=True)
class Verdict:
    blocked: bool
    text: str
    grounding: float | None
    relevance: float | None
    masked: list[str]


def read_verdict(answer: str, response: dict) -> Verdict:
    """Reduce an ApplyGuardrail response to a Verdict."""
    raise NotImplementedError("loop over the assessments; collect scores, blocked and masked; then pick the text")


def apply_guard(response: dict, question: str, sources: list[str], guard) -> dict:
    """Ask the guard about an answer our own rule accepted, and apply its verdict."""
    raise NotImplementedError("return early when there is no guard or nothing to check; else call it once")
