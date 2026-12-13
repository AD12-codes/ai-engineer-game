"""Lesson 39, challenge 1: the triage_ticket tool, with the network swapped for a function."""
import json

TINYSERVE_MODEL = "tinyserve-triage"

# Copied from tinyserve/triage/. The model was trained on exactly this prompt and schema.
SYSTEM_PROMPT = (
    "You triage customer support tickets. Reply with one JSON object and nothing else. "
    'Keys: "intent" (one of: billing, refund, shipping, account_access, bug_report, '
    'cancellation, how_to, other), "priority" (low, medium or high), '
    '"product" (the product named in the ticket, or null), '
    '"summary" (one sentence, at most 200 characters).'
)
INTENTS = ("billing", "refund", "shipping", "account_access", "bug_report", "cancellation", "how_to", "other")
PRIORITIES = ("low", "medium", "high")


class HTTPError(Exception):
    """Stands in for httpx.HTTPError: anything that went wrong talking to the server."""


class ConnectError(HTTPError):
    """Nothing is listening on the port."""


class HTTPStatusError(HTTPError):
    """The server answered with a 4xx or 5xx status."""


def validate_triage(raw: str) -> dict:
    """Parse the model's reply and check it against the triage schema.

    Returns the dict with its four keys. Raises ValueError if anything is wrong.
    """
    data = json.loads(raw.strip())  # JSONDecodeError is a ValueError
    if not isinstance(data, dict):
        raise ValueError("the reply is not a JSON object")
    if set(data) != {"intent", "priority", "product", "summary"}:
        raise ValueError(f"wrong keys: {sorted(data)}")
    if data["intent"] not in INTENTS:
        raise ValueError(f"unknown intent: {data['intent']!r}")
    if data["priority"] not in PRIORITIES:
        raise ValueError(f"unknown priority: {data['priority']!r}")
    if data["product"] is not None and not isinstance(data["product"], str):
        raise ValueError("product must be a string or null")
    summary = data["summary"]
    if not isinstance(summary, str) or not 1 <= len(summary) <= 200:
        raise ValueError("summary must be a string of 1 to 200 characters")
    return data


def triage_ticket(text: str, post) -> dict:
    """Call tinyserve through `post`. Always returns a dict: the triage, or {"error": ...}."""
    try:
        body = post({
            "model": TINYSERVE_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            "temperature": 0,
            "max_tokens": 200,
        })
        raw = body["choices"][0]["message"]["content"]
    except (HTTPError, KeyError, IndexError) as exc:
        return {"error": f"tinyserve unavailable: {type(exc).__name__}"}
    try:
        triage = validate_triage(raw)
    except ValueError:
        return {"error": "tinyserve returned an invalid triage", "raw": raw[:200]}
    usage = body.get("usage", {})
    return triage | {
        "model": TINYSERVE_MODEL,
        "input_tokens": usage.get("prompt_tokens", 0),
        "output_tokens": usage.get("completion_tokens", 0),
    }
