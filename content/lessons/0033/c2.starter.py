"""Standardise features with statistics taken from the training rows only."""
import math


def train_stats(rows: list[list[float]]) -> tuple[list[float], list[float]]:
    """Return (mean, std) per column. Population std. A std of 0 is stored as 1.0."""
    raise NotImplementedError("write train_stats")


def standardise(rows: list[list[float]], mean: list[float], std: list[float]) -> list[list[float]]:
    """Return new rows of (value - mean) / std. The input rows stay as they are."""
    raise NotImplementedError("write standardise")


def prepare(train: list[list[float]], val: list[list[float]]) -> dict:
    """Statistics from train, applied to train and val: {"train", "val", "mean", "std"}."""
    raise NotImplementedError("write prepare")
