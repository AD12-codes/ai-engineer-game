TYPES = [("F16", 16.0), ("Q8_0", 8.5), ("Q4_K_M", 4.89)]


def bits_per_weight(bits: int, block_size: int, scale_bits: int = 16) -> float:
    """Bits per weight when each block of block_size weights also stores one scale."""
    return (bits * block_size + scale_bits) / block_size


def size_gb(params: float, bpw: float) -> float:
    """Model size in GB (1e9 bytes) for a parameter count and a number of bits per weight."""
    return params * bpw / 8 / 1e9


def size_table(params: float, types: list[tuple[str, float]]) -> list[str]:
    """One line per type: the name padded to 7 characters, the size with two decimals, 'GB'."""
    return [f"{name:7} {size_gb(params, bpw):5.2f} GB" for name, bpw in types]


def best_fit(params: float, types: list[tuple[str, float]], budget_gb: float) -> str | None:
    """The name of the highest-precision type that fits in budget_gb, or None."""
    fitting = [(bpw, name) for name, bpw in types if size_gb(params, bpw) <= budget_gb]
    if not fitting:
        return None
    return max(fitting)[1]
