"""Lesson 25, challenge 2: check the model's final answer by hand.

This is what FinalAnswer.model_validate does for you in the lesson.
"""

CONFIDENCE = ("high", "medium", "low")


def final_answer_errors(args: dict) -> list[str]:
    """Every problem with args, in the order answer, sources, confidence. [] means valid."""
    raise NotImplementedError("check answer, then sources, then confidence, and collect the messages")


def parse_final_answer(args: dict) -> dict:
    """Return a clean {"answer", "sources", "confidence"} dict, or raise ValueError listing the errors."""
    raise NotImplementedError("raise ValueError('; '.join(errors)) or build a new dict")
