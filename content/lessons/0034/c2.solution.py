"""Build a confusion matrix and read precision, recall and the worst pairs off it."""


def confusion(gold: list[str], pred: list[str], labels: list[str]) -> list[list[int]]:
    """matrix[g][p]: frames whose right answer is labels[g] and whose prediction is labels[p]."""
    if len(gold) != len(pred):
        raise ValueError(f"{len(gold)} gold labels but {len(pred)} predictions")
    index = {label: i for i, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for g, p in zip(gold, pred):
        matrix[index[g]][index[p]] += 1
    return matrix


def precision(matrix: list[list[int]], i: int) -> float:
    """Diagonal cell over the column total. 0.0 when the model never said this label."""
    said = sum(row[i] for row in matrix)
    return matrix[i][i] / said if said else 0.0


def recall(matrix: list[list[int]], i: int) -> float:
    """Diagonal cell over the row total. 0.0 when no frame has this label."""
    support = sum(matrix[i])
    return matrix[i][i] / support if support else 0.0


def top_confusions(matrix: list[list[int]], labels: list[str], k: int = 3) -> list[tuple[str, str, int]]:
    """The k largest off-diagonal cells as (gold_label, predicted_label, count), biggest first."""
    cells = [(labels[g], labels[p], count)
             for g, row in enumerate(matrix) for p, count in enumerate(row)
             if g != p and count > 0]
    return sorted(cells, key=lambda cell: -cell[2])[:k]
