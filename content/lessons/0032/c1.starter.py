# Lesson 32, challenge 1: de-duplicate, split with a fixed seed, check for leakage, write chat rows.
# Replace each NotImplementedError with your code. Keep the names and signatures.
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
    raise NotImplementedError("remember the normalised texts you have seen in a set")


def split(examples: list[dict], seed: int = 42) -> dict[str, list[dict]]:
    """Shuffle a copy with a fixed seed, then cut it into test (10%), val (10%) and train."""
    raise NotImplementedError("copy, shuffle with random.Random(seed), slice three ways")


def check_no_leakage(parts: dict[str, list[dict]]) -> None:
    """Raise ValueError if any two of the three lists share a ticket."""
    raise NotImplementedError("one set of normalised tickets per list, then intersect the pairs")


def to_chat(example: dict) -> dict:
    """One training row in the chat format: system, user and assistant messages."""
    raise NotImplementedError("id plus three messages; the assistant content is compact JSON in FIELDS order")
