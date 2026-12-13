def quantise(weights: list[float], bits: int) -> tuple[list[int], float]:
    """Store floats as integers in -qmax..qmax plus one scale. qmax = 2 ** (bits - 1) - 1."""
    qmax = 2 ** (bits - 1) - 1
    largest = max(abs(w) for w in weights)
    scale = largest / qmax if largest > 0 else 1.0
    return [round(w / scale) for w in weights], scale


def dequantise(ints: list[int], scale: float) -> list[float]:
    """Turn the stored integers back into floats."""
    return [q * scale for q in ints]


def max_error(weights: list[float], bits: int) -> float:
    """The largest absolute difference between a weight and its quantised-then-dequantised value."""
    ints, scale = quantise(weights, bits)
    restored = dequantise(ints, scale)
    return max(abs(w - r) for w, r in zip(weights, restored))


def quantise_blocks(weights: list[float], bits: int, block_size: int) -> list[tuple[list[int], float]]:
    """Quantise consecutive blocks separately, so each block gets its own scale."""
    return [quantise(weights[i : i + block_size], bits) for i in range(0, len(weights), block_size)]
