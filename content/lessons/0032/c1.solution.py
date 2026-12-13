import json
import random

INTENTS = ["billing", "refund", "shipping", "account_access", "bug_report", "cancellation", "how_to", "other"]
FIELDS = ["intent", "priority", "product", "summary"]

SYSTEM_PROMPT = (
    "You triage customer support tickets. Reply with one JSON object and nothing else. "
    'Keys: "intent" (one of: ' + ", ".join(INTENTS) + '), '
    '"priority" (low, medium or high), '
    '"product" (the product named in the ticket, or null), '
    '"summary" (one sentence, at most 200 characters).'
)


def normalise(text: str) -> str:
    """Lower-case and squeeze whitespace, so near-identical tickets compare equal."""
    return " ".join(text.lower().split())


def dedupe(examples: list[dict]) -> list[dict]:
    """Keep the first example for each normalised ticket text."""
    seen: set[str] = set()
    unique = []
    for ex in examples:
        key = normalise(ex["ticket"])
        if key not in seen:
            seen.add(key)
            unique.append(ex)
    return unique


def split(examples: list[dict], seed: int = 42) -> dict[str, list[dict]]:
    """Shuffle a copy with a fixed seed, then cut it into test (10%), val (10%) and train."""
    rows = examples[:]
    random.Random(seed).shuffle(rows)
    n_val = n_test = len(rows) // 10
    return {
        "test": rows[:n_test],
        "val": rows[n_test : n_test + n_val],
        "train": rows[n_test + n_val :],
    }


def check_no_leakage(parts: dict[str, list[dict]]) -> None:
    """Raise ValueError if any two of the three lists share a ticket."""
    keys = {name: {normalise(ex["ticket"]) for ex in rows} for name, rows in parts.items()}
    for a, b in [("train", "val"), ("train", "test"), ("val", "test")]:
        shared = keys[a] & keys[b]
        if shared:
            raise ValueError(f"leakage: {len(shared)} tickets are in both {a} and {b}")


def to_chat(example: dict) -> dict:
    """One training row in the chat format: system, user and assistant messages."""
    label = {field: example["label"][field] for field in FIELDS}
    return {
        "id": example["id"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": example["ticket"]},
            {"role": "assistant", "content": json.dumps(label, separators=(",", ":"), ensure_ascii=False)},
        ],
    }
