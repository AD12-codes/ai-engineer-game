"""Lesson 39, challenge 1: the triage_ticket tool, with the network swapped for a function.

In opsagent the tool calls tinyserve through httpx and validates the reply with
pydantic. Neither is in the standard library, so here:
  - `post(body)` stands in for `client.post(...)`, `raise_for_status()` and `.json()`.
    It returns the parsed response body (a dict) or raises one of the errors below.
  - you validate the reply by hand in `validate_triage`.
"""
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
    raise NotImplementedError("json.loads, then check the keys and each field")


def triage_ticket(text: str, post) -> dict:
    """Call tinyserve through `post`. Always returns a dict: the triage, or {"error": ...}."""
    raise NotImplementedError("build the request, call post, turn each failure into an error dict")
