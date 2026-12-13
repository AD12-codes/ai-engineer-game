"""Lesson 39, challenge 2: fall back to the large model, and work out what each backend costs.

`small` and `large` are functions `text -> dict`, such as triage_ticket (tinyserve)
and triage_with_large_model (Bedrock). Each returns either the triage fields or
{"error": "..."}. Neither raises.
"""


def route_triage(text: str, small, large) -> dict:
    """Try the small model first; use the large one only if the small one returned an error."""
    raise NotImplementedError("call small; on an error dict call large; record which backend answered")


def api_cost_per_1000(input_tokens: int, output_tokens: int,
                      input_price: float, output_price: float) -> float:
    """Dollars per 1,000 tickets on a pay-per-token model. Prices are dollars per million tokens."""
    raise NotImplementedError("tokens times price, per million, times 1000 tickets")


def self_hosted_cost_per_1000(machine_price_per_hour: float, seconds_per_ticket: float) -> float:
    """Dollars per 1,000 tickets on your own machine, if it is busy for the whole hour."""
    raise NotImplementedError("price per hour divided by tickets per hour, times 1000")


def break_even_tickets_per_hour(api_per_1000: float, machine_price_per_hour: float,
                                seconds_per_ticket: float) -> float | None:
    """Tickets per hour at which the machine costs the same as the API, or None if it never does."""
    raise NotImplementedError("machine price divided by the API cost of one ticket; None if above capacity")
