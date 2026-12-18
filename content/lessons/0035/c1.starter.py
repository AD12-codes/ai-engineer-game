"""Store a layer's weights as small whole numbers plus one scale."""


def quantise_layer(w: list[list[float]], bits: int = 8) -> tuple[list[list[int]], float]:
    """Symmetric: zero stays zero, the largest weight becomes +levels or -levels.

    levels = 2 ** (bits - 1) - 1, scale = largest absolute weight / levels (1.0 if all zero).
    """
    raise NotImplementedError("write quantise_layer")


def dequantise_layer(w_q: list[list[int]], scale: float) -> list[list[float]]:
    """Each stored whole number times the scale."""
    raise NotImplementedError("write dequantise_layer")


def worst_error(w: list[list[float]], bits: int = 8) -> tuple[float, float]:
    """(largest round-trip error, the bound scale / 2)."""
    raise NotImplementedError("write worst_error")
