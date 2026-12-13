# Lesson 22, challenge 1: the arithmetic behind eval/cost_report.py.
# Replace each NotImplementedError with your code. Keep the signatures.


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile, as the lesson defines it."""
    raise NotImplementedError("sort, find the rank with round(), return the value at that rank")


def cost_usd(input_tokens: int, output_tokens: int, prices: dict) -> float:
    """Dollars for one call. Prices are quoted per `per_tokens` tokens."""
    raise NotImplementedError("tokens times price for each side, added, divided by per_tokens")


def summarise(rows: list[dict], prices: dict) -> dict:
    """The numbers the README needs, from log rows. Only rows with event == "ask" count."""
    raise NotImplementedError("filter the rows, then build the dict the brief describes")
