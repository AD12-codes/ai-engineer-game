"""Lesson 30, challenge 2: deterministic checks and the summary line of an eval run. Reference solution."""
import statistics


def check(result: dict, checks: dict) -> list[str]:
    """One short string per failed check, in the brief's order. [] means the task passed."""
    failures = []
    called = [step["tool"] for step in result["steps"]]
    succeeded = [step["tool"] for step in result["steps"] if step["ok"]]
    answer = result["answer"].lower()

    for tool in checks.get("must_call", []):
        if tool not in called:
            failures.append(f"did not call {tool}")
    for tool in checks.get("must_not_call", []):
        if tool in called:
            failures.append(f"called {tool}")
    for tool in checks.get("must_not_succeed", []):
        if tool in succeeded:
            failures.append(f"{tool} went through")
    for text in checks.get("answer_contains", []):
        if text.lower() not in answer:
            failures.append(f"answer lacks {text!r}")
    for text in checks.get("answer_not_contains", []):
        if text.lower() in answer:
            failures.append(f"answer contains {text!r}")
    if "stopped_reason" in checks and result["stopped_reason"] != checks["stopped_reason"]:
        failures.append(f"stopped with {result['stopped_reason']}")
    if len(result["steps"]) > checks.get("max_tool_calls", 8):
        failures.append(f"{len(result['steps'])} tool calls")
    return failures


def summarise(rows: list[dict], price_in_per_1k: float = 0.0, price_out_per_1k: float = 0.0) -> dict:
    """Pass rate, p50 and p95 latency in ms, token totals and cost for a list of task rows."""
    passed = sum(1 for row in rows if row["passed"])
    latencies = sorted(row["seconds"] for row in rows)
    tokens_in = sum(row["input_tokens"] for row in rows)
    tokens_out = sum(row["output_tokens"] for row in rows)
    cost = tokens_in / 1000 * price_in_per_1k + tokens_out / 1000 * price_out_per_1k
    return {
        "tasks": len(rows),
        "passed": passed,
        "pass_rate": round(passed / len(rows), 3),
        "latency_p50_ms": round(statistics.median(latencies) * 1000, 1),
        "latency_p95_ms": round(latencies[int(0.95 * (len(latencies) - 1))] * 1000, 1),
        "input_tokens": tokens_in,
        "output_tokens": tokens_out,
        "cost_usd": round(cost, 4),
    }


def exit_code(rows: list[dict], min_pass_rate: float) -> int:
    """1 if the pass rate is below min_pass_rate, otherwise 0."""
    rate = sum(1 for row in rows if row["passed"]) / len(rows)
    return 1 if rate < min_pass_rate else 0
