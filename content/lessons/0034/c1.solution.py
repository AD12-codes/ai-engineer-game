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
    got = parse(raw)
    if got is None:
        try:
            json.loads(raw.strip())
        except json.JSONDecodeError:
            return "not_json"
        return "bad_schema"
    if got["intent"] != want["intent"]:
        return f"intent: {want['intent']} -> {got['intent']}"
    if got["priority"] != want["priority"]:
        return f"priority: {want['priority']} -> {got['priority']}"
    return "ok"


def group_errors(gold: dict[str, dict], preds: dict[str, str]) -> dict[str, list[str]]:
    """Map each category to the ids that fall in it, in the order of gold."""
    groups: dict[str, list[str]] = defaultdict(list)
    for id_, want in gold.items():
        groups[category(want, preds.get(id_, ""))].append(id_)
    return dict(groups)


def report(groups: dict[str, list[str]]) -> list[str]:
    """One line per category, largest first: the count in 4 characters, two spaces, the name."""
    counts = Counter({name: len(ids) for name, ids in groups.items()})
    return [f"{n:4}  {name}" for name, n in counts.most_common()]
