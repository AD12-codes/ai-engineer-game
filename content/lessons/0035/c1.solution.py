"""Store a layer's weights as small whole numbers plus one scale."""


def quantise_layer(w: list[list[float]], bits: int = 8) -> tuple[list[list[int]], float]:
    """Symmetric: zero stays zero, the largest weight becomes +levels or -levels."""
    levels = 2 ** (bits - 1) - 1  # 127 for int8
    biggest = max(abs(v) for row in w for v in row)
    scale = biggest / levels if biggest > 0 else 1.0
    return [[round(v / scale) for v in row] for row in w], scale


def dequantise_layer(w_q: list[list[int]], scale: float) -> list[list[float]]:
    """Each stored whole number times the scale."""
    return [[q * scale for q in row] for row in w_q]


def worst_error(w: list[list[float]], bits: int = 8) -> tuple[float, float]:
    """(largest round-trip error, the bound scale / 2)."""
    w_q, scale = quantise_layer(w, bits)
    back = dequantise_layer(w_q, scale)
    worst = max(abs(a - b) for row_a, row_b in zip(w, back) for a, b in zip(row_a, row_b))
    return worst, scale / 2
