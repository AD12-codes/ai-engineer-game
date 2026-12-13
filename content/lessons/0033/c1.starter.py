# Lesson 33, challenge 1: the arithmetic of LoRA.
# Replace each NotImplementedError with your code. Keep the names and signatures.

Matrix = list[list[float]]


def matmul(X: Matrix, Y: Matrix) -> Matrix:
    """Matrix product X·Y. X is n x m, Y is m x p, the result is n x p."""
    return [[sum(X[i][k] * Y[k][j] for k in range(len(Y))) for j in range(len(Y[0]))] for i in range(len(X))]


def matvec(X: Matrix, v: list[float]) -> list[float]:
    """Matrix times vector: one number per row of X."""
    return [sum(a * b for a, b in zip(row, v)) for row in X]


def lora_params(d_out: int, d_in: int, r: int) -> int:
    """Trainable weights in one adapter: A is r x d_in, B is d_out x r."""
    raise NotImplementedError("add the sizes of A and B")


def trainable_fraction(shapes: list[tuple[int, int]], r: int) -> float:
    """Adapter weights for all the target matrices, divided by the weights in the full matrices."""
    raise NotImplementedError("sum lora_params over the shapes, sum d_out * d_in, divide")


def delta(A: Matrix, B: Matrix, alpha: float) -> Matrix:
    """The low-rank update (alpha / r) · B·A, where r is the number of rows of A."""
    raise NotImplementedError("matmul(B, A), then multiply every entry by alpha / r")


def merge(W: Matrix, A: Matrix, B: Matrix, alpha: float) -> Matrix:
    """A new matrix W + (alpha / r) · B·A. W itself is left unchanged."""
    raise NotImplementedError("add delta to W entry by entry, building new rows")


def forward(W: Matrix, A: Matrix, B: Matrix, alpha: float, x: list[float]) -> list[float]:
    """The adapted layer: W·x + (alpha / r) · B·(A·x), without building B·A."""
    raise NotImplementedError("two matvec calls for the adapter path, one for the base path")
