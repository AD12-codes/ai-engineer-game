# Lesson 35, challenge 2: estimate model file sizes from bits per weight.
# Replace each NotImplementedError with your code. Keep the names and signatures.

TYPES = [("F16", 16.0), ("Q8_0", 8.5), ("Q4_K_M", 4.89)]


def bits_per_weight(bits: int, block_size: int, scale_bits: int = 16) -> float:
    """Bits per weight when each block of block_size weights also stores one scale."""
    raise NotImplementedError("the bits of one whole block, divided by the weights in it")


def size_gb(params: float, bpw: float) -> float:
    """Model size in GB (1e9 bytes) for a parameter count and a number of bits per weight."""
    raise NotImplementedError("bits in total, then bytes, then GB")


def size_table(params: float, types: list[tuple[str, float]]) -> list[str]:
    """One line per type: the name padded to 7 characters, the size with two decimals, 'GB'."""
    raise NotImplementedError('f"{name:7} {gb:5.2f} GB" for each type')


def best_fit(params: float, types: list[tuple[str, float]], budget_gb: float) -> str | None:
    """The name of the highest-precision type that fits in budget_gb, or None."""
    raise NotImplementedError("keep the types that fit, then pick the one with the most bits per weight")
