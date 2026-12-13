def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile, as the lesson defines it."""
    ordered = sorted(values)
    rank = max(1, round(p / 100 * len(ordered)))
    return ordered[rank - 1]


def cost_usd(input_tokens: int, output_tokens: int, prices: dict) -> float:
    """Dollars for one call. Prices are quoted per `per_tokens` tokens."""
    return (
        input_tokens * prices["input_usd"] + output_tokens * prices["output_usd"]
    ) / prices["per_tokens"]


def summarise(rows: list[dict], prices: dict) -> dict:
    """The numbers the README needs, from log rows. Only rows with event == "ask" count."""
    rows = [r for r in rows if r.get("event") == "ask"]
    n = len(rows)
    latency = [r["latency_ms"] for r in rows]
    costs = [cost_usd(r["input_tokens"], r["output_tokens"], prices) for r in rows]
    mean_cost = sum(costs) / n
    input_cost = sum(r["input_tokens"] for r in rows) * prices["input_usd"] / prices["per_tokens"]
    return {
        "queries": n,
        "p50_ms": percentile(latency, 50),
        "p95_ms": percentile(latency, 95),
        "cost_per_query": mean_cost,
        "cost_per_1000": mean_cost * 1000,
        "input_share": input_cost / sum(costs),
    }
