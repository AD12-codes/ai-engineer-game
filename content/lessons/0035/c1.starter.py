# Lesson 35, challenge 1: quantise a list of weights by hand.
# Replace each NotImplementedError with your code. Keep the names and signatures.


def quantise(weights: list[float], bits: int) -> tuple[list[int], float]:
    """Store floats as integers in -qmax..qmax plus one scale. qmax = 2 ** (bits - 1) - 1."""
    raise NotImplementedError("scale = largest absolute weight / qmax, then round(w / scale) for each weight")


def dequantise(ints: list[int], scale: float) -> list[float]:
    """Turn the stored integers back into floats."""
    raise NotImplementedError("multiply each integer by the scale")


def max_error(weights: list[float], bits: int) -> float:
    """The largest absolute difference between a weight and its quantised-then-dequantised value."""
    raise NotImplementedError("round trip through quantise and dequantise, then compare pairwise")


def quantise_blocks(weights: list[float], bits: int, block_size: int) -> list[tuple[list[int], float]]:
    """Quantise consecutive blocks separately, so each block gets its own scale."""
    raise NotImplementedError("slice weights[i : i + block_size] for i in steps of block_size")
