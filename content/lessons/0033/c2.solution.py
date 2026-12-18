"""Standardise features with statistics taken from the training rows only."""
import math


def train_stats(rows: list[list[float]]) -> tuple[list[float], list[float]]:
    """Return (mean, std) per column. Population std. A std of 0 is stored as 1.0."""
    n = len(rows)
    mean, std = [], []
    for column in zip(*rows):
        m = sum(column) / n
        s = math.sqrt(sum((v - m) ** 2 for v in column) / n)
        mean.append(m)
        std.append(s if s > 0 else 1.0)
    return mean, std


def standardise(rows: list[list[float]], mean: list[float], std: list[float]) -> list[list[float]]:
    """Return new rows of (value - mean) / std. The input rows stay as they are."""
    return [[(v - m) / s for v, m, s in zip(row, mean, std)] for row in rows]


def prepare(train: list[list[float]], val: list[list[float]]) -> dict:
    """Statistics from train, applied to train and val: {"train", "val", "mean", "std"}."""
    mean, std = train_stats(train)
    return {"train": standardise(train, mean, std), "val": standardise(val, mean, std), "mean": mean, "std": std}
