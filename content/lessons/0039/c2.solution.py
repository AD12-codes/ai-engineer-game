"""Lesson 39, challenge 2: fall back to the large model, and work out what each backend costs."""


def route_triage(text: str, small, large) -> dict:
    """Try the small model first; use the large one only if the small one returned an error."""
    first = small(text)
    if "error" not in first:
        return first | {"backend": "tinyserve"}
    second = large(text)
    if "error" not in second:
        return second | {"backend": "large", "fallback_reason": first["error"]}
    return {"error": "triage unavailable", "tried": ["tinyserve", "large"]}


def api_cost_per_1000(input_tokens: int, output_tokens: int,
                      input_price: float, output_price: float) -> float:
    """Dollars per 1,000 tickets on a pay-per-token model. Prices are dollars per million tokens."""
    per_ticket = (input_tokens * input_price + output_tokens * output_price) / 1_000_000
    return per_ticket * 1000


def self_hosted_cost_per_1000(machine_price_per_hour: float, seconds_per_ticket: float) -> float:
    """Dollars per 1,000 tickets on your own machine, if it is busy for the whole hour."""
    tickets_per_hour = 3600 / seconds_per_ticket
    return machine_price_per_hour / tickets_per_hour * 1000


def break_even_tickets_per_hour(api_per_1000: float, machine_price_per_hour: float,
                                seconds_per_ticket: float) -> float | None:
    """Tickets per hour at which the machine costs the same as the API, or None if it never does."""
    api_per_ticket = api_per_1000 / 1000
    needed = machine_price_per_hour / api_per_ticket
    capacity = 3600 / seconds_per_ticket
    return needed if needed <= capacity else None
