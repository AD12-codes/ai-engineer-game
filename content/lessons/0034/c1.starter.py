# Lesson 34, challenge 1: name each error, then count the groups.
# Replace each NotImplementedError with your code. Keep the names and signatures.
import json
from collections import Counter, defaultdict

INTENTS = ["billing", "refund", "shipping", "account_access", "bug_report", "cancellation", "how_to", "other"]
PRIORITIES = ["low", "medium", "high"]


def parse(raw: str) -> dict | None:
    """Strict: the whole reply must be one JSON object that fits the schema (lesson 32)."""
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


def category(want: dict, raw: str) -> str:
    """Name the first thing that went wrong with one reply, or 'ok'."""
    raise NotImplementedError("parse first; if that fails, json.loads decides between not_json and bad_schema")


def group_errors(gold: dict[str, dict], preds: dict[str, str]) -> dict[str, list[str]]:
    """Map each category to the ids that fall in it, in the order of gold."""
    raise NotImplementedError("a defaultdict(list), filled in one loop over gold")


def report(groups: dict[str, list[str]]) -> list[str]:
    """One line per category, largest first: the count in 4 characters, two spaces, the name."""
    raise NotImplementedError("a Counter of group sizes, then most_common()")
