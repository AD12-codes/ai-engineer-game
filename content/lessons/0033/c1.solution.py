Matrix = list[list[float]]


def matmul(X: Matrix, Y: Matrix) -> Matrix:
    """Matrix product X·Y. X is n x m, Y is m x p, the result is n x p."""
    return [[sum(X[i][k] * Y[k][j] for k in range(len(Y))) for j in range(len(Y[0]))] for i in range(len(X))]


def matvec(X: Matrix, v: list[float]) -> list[float]:
    """Matrix times vector: one number per row of X."""
    return [sum(a * b for a, b in zip(row, v)) for row in X]


def lora_params(d_out: int, d_in: int, r: int) -> int:
    """Trainable weights in one adapter: A is r x d_in, B is d_out x r."""
    return r * (d_in + d_out)


def trainable_fraction(shapes: list[tuple[int, int]], r: int) -> float:
    """Adapter weights for all the target matrices, divided by the weights in the full matrices."""
    adapter = sum(lora_params(d_out, d_in, r) for d_out, d_in in shapes)
    full = sum(d_out * d_in for d_out, d_in in shapes)
    return adapter / full


def delta(A: Matrix, B: Matrix, alpha: float) -> Matrix:
    """The low-rank update (alpha / r) · B·A, where r is the number of rows of A."""
    scale = alpha / len(A)
    return [[scale * value for value in row] for row in matmul(B, A)]


def merge(W: Matrix, A: Matrix, B: Matrix, alpha: float) -> Matrix:
    """A new matrix W + (alpha / r) · B·A. W itself is left unchanged."""
    update = delta(A, B, alpha)
    return [[w + d for w, d in zip(w_row, d_row)] for w_row, d_row in zip(W, update)]


def forward(W: Matrix, A: Matrix, B: Matrix, alpha: float, x: list[float]) -> list[float]:
    """The adapted layer: W·x + (alpha / r) · B·(A·x), without building B·A."""
    scale = alpha / len(A)
    base = matvec(W, x)
    low = matvec(B, matvec(A, x))
    return [b + scale * l for b, l in zip(base, low)]
