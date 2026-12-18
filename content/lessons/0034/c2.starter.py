"""Build a confusion matrix and read precision, recall and the worst pairs off it."""


def confusion(gold: list[str], pred: list[str], labels: list[str]) -> list[list[int]]:
    """matrix[g][p]: frames whose right answer is labels[g] and whose prediction is labels[p]."""
    raise NotImplementedError("write confusion")


def precision(matrix: list[list[int]], i: int) -> float:
    """Diagonal cell over the column total. 0.0 when the model never said this label."""
    raise NotImplementedError("write precision")


def recall(matrix: list[list[int]], i: int) -> float:
    """Diagonal cell over the row total. 0.0 when no frame has this label."""
    raise NotImplementedError("write recall")


def top_confusions(matrix: list[list[int]], labels: list[str], k: int = 3) -> list[tuple[str, str, int]]:
    """The k largest off-diagonal cells as (gold_label, predicted_label, count), biggest first."""
    raise NotImplementedError("write top_confusions")
