# Lesson 32, challenge 2: the strict scorer.
# Replace each NotImplementedError with your code. Keep the names and signatures.
import json

INTENTS = ["billing", "refund", "shipping", "account_access", "bug_report", "cancellation", "how_to", "other"]
PRIORITIES = ["low", "medium", "high"]


def same_product(a: str | None, b: str | None) -> bool:
    """Products match ignoring case and outer spaces; None counts as an empty string."""
    return (a or "").strip().lower() == (b or "").strip().lower()


def parse(raw: str) -> dict | None:
    """Strict: the whole reply must be one JSON object that fits the schema."""
    raise NotImplementedError("json.loads the stripped text, then check keys, enums and types")


def score(gold: dict[str, dict], preds: dict[str, str]) -> dict[str, float]:
    """Five rates, each divided by the number of gold rows."""
    raise NotImplementedError("count valid_json, intent, priority, product and exact, then divide by len(gold)")
