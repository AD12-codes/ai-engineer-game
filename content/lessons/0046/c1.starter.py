# Lesson 46, challenge 1: a split that never moves, and the sum that decides the job.
# Replace each NotImplementedError with your code. Keep the signatures.
import hashlib
import math


def is_held_out(question: str, share: float = 0.2) -> bool:
    """True for about `share` of all questions, and always the same ones."""
    raise NotImplementedError("normalise, hash with sha256, compare the first byte / 256 with share")


def split(questions: list[str], share: float = 0.2) -> tuple[list[str], list[str]]:
    """(train, held_out), without repeats or empty lines."""
    raise NotImplementedError("remember the normalised questions you have seen; route each new one by is_held_out")


def break_even(plan: dict) -> dict:
    """saving_per_query, queries_to_cover_month and months_to_repay for a distillation plan."""
    raise NotImplementedError("cost per query for each model, the saving, then two math.ceil divisions")
