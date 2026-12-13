"""Lesson 40, challenge 1: carry the estimate through.

users -> messages -> tokens -> money and machines.
Prices are dollars per million tokens.
"""
import math


def estimate(users: int, active_share: float, messages_each: int,
             tokens_in: int, tokens_out: int, peak_factor: float = 5.0) -> dict:
    """Load for one day.

    Keys: messages_per_day, avg_per_second, peak_per_second,
    input_tokens_per_day, output_tokens_per_day.
    """
    raise NotImplementedError("users x share x messages, then divide by 86,400 and multiply by tokens")


def daily_cost(input_tokens_per_day: float, output_tokens_per_day: float,
               input_price: float, output_price: float,
               cached_share: float = 0.0, cached_input_price: float = 0.0) -> float:
    """Dollars per day. `cached_share` of the input tokens is billed at `cached_input_price`."""
    raise NotImplementedError("split the input tokens into cached and uncached, price each per million")


def replicas_needed(peak_per_second: float, tokens_out: int,
                    replica_tokens_per_second: float, target_utilisation: float = 0.7) -> int:
    """Model servers needed to generate the peak's output tokens, each kept below the target utilisation."""
    raise NotImplementedError("peak output tokens per second over usable tokens per second, rounded up")
