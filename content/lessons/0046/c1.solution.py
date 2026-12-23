import hashlib
import math


def normalise(question: str) -> str:
    return " ".join(question.lower().split())


def is_held_out(question: str, share: float = 0.2) -> bool:
    """True for about `share` of all questions, and always the same ones."""
    digest = hashlib.sha256(normalise(question).encode("utf-8")).digest()
    return digest[0] / 256 < share


def split(questions: list[str], share: float = 0.2) -> tuple[list[str], list[str]]:
    """(train, held_out), without repeats or empty lines."""
    seen: set[str] = set()
    train, held_out = [], []
    for question in questions:
        key = normalise(question)
        if not key or key in seen:
            continue
        seen.add(key)
        (held_out if is_held_out(question, share) else train).append(question)
    return train, held_out


def cost_per_query(model: dict, input_tokens: int, output_tokens: int) -> float:
    return (input_tokens * model["input_usd"] + output_tokens * model["output_usd"]) / 1_000_000


def break_even(plan: dict) -> dict:
    """saving_per_query, queries_to_cover_month and months_to_repay for a distillation plan."""
    tokens = plan["input_tokens"], plan["output_tokens"]
    saving = cost_per_query(plan["teacher"], *tokens) - cost_per_query(plan["student"], *tokens)
    monthly_saving = saving * plan["queries_per_month"] - plan["monthly_fixed_usd"]
    return {
        "saving_per_query": saving,
        "queries_to_cover_month": math.ceil(plan["monthly_fixed_usd"] / saving) if saving > 0 else None,
        "months_to_repay": math.ceil(plan["one_off_usd"] / monthly_saving) if monthly_saving > 0 else None,
    }
