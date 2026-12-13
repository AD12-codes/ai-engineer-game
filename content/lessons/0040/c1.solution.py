"""Lesson 40, challenge 1: carry the estimate through."""
import math

SECONDS_PER_DAY = 86_400


def estimate(users: int, active_share: float, messages_each: int,
             tokens_in: int, tokens_out: int, peak_factor: float = 5.0) -> dict:
    """Load for one day."""
    messages = users * active_share * messages_each
    average = messages / SECONDS_PER_DAY
    return {
        "messages_per_day": messages,
        "avg_per_second": average,
        "peak_per_second": average * peak_factor,
        "input_tokens_per_day": messages * tokens_in,
        "output_tokens_per_day": messages * tokens_out,
    }


def daily_cost(input_tokens_per_day: float, output_tokens_per_day: float,
               input_price: float, output_price: float,
               cached_share: float = 0.0, cached_input_price: float = 0.0) -> float:
    """Dollars per day. `cached_share` of the input tokens is billed at `cached_input_price`."""
    cached = input_tokens_per_day * cached_share
    fresh = input_tokens_per_day - cached
    dollars = fresh * input_price + cached * cached_input_price + output_tokens_per_day * output_price
    return dollars / 1_000_000


def replicas_needed(peak_per_second: float, tokens_out: int,
                    replica_tokens_per_second: float, target_utilisation: float = 0.7) -> int:
    """Model servers needed to generate the peak's output tokens, each kept below the target utilisation."""
    demand = peak_per_second * tokens_out
    usable = replica_tokens_per_second * target_utilisation
    return max(1, math.ceil(demand / usable))
