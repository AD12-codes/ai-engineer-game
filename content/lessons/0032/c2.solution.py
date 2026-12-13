import json

INTENTS = ["billing", "refund", "shipping", "account_access", "bug_report", "cancellation", "how_to", "other"]
PRIORITIES = ["low", "medium", "high"]


def same_product(a: str | None, b: str | None) -> bool:
    """Products match ignoring case and outer spaces; None counts as an empty string."""
    return (a or "").strip().lower() == (b or "").strip().lower()


def parse(raw: str) -> dict | None:
    """Strict: the whole reply must be one JSON object that fits the schema."""
    try:
        obj = json.loads(raw.strip())
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict) or set(obj) != {"intent", "priority", "product", "summary"}:
        return None
    if obj["intent"] not in INTENTS or obj["priority"] not in PRIORITIES:
        return None
    if obj["product"] is not None and not isinstance(obj["product"], str):
        return None
    if not isinstance(obj["summary"], str) or not 1 <= len(obj["summary"]) <= 200:
        return None
    return obj


def score(gold: dict[str, dict], preds: dict[str, str]) -> dict[str, float]:
    """Five rates, each divided by the number of gold rows."""
    n = len(gold)
    counts = {"valid_json": 0, "intent": 0, "priority": 0, "product": 0, "exact": 0}
    for id_, want in gold.items():
        got = parse(preds.get(id_, ""))
        if got is None:
            continue  # an invalid reply scores zero on every field
        counts["valid_json"] += 1
        ok_intent = got["intent"] == want["intent"]
        ok_priority = got["priority"] == want["priority"]
        counts["intent"] += ok_intent
        counts["priority"] += ok_priority
        counts["product"] += same_product(got["product"], want["product"])
        counts["exact"] += ok_intent and ok_priority
    return {name: value / n for name, value in counts.items()}
