# Lesson 22, challenge 2: the Rust vs Python table for the README.
# Replace each NotImplementedError with your code. Keep the signatures.

HEADER = "| Task | Python | Rust | Speed-up |"
RULE = "| --- | --- | --- | --- |"


def speed_up(python: float, rust: float, higher_is_better: bool = False) -> float:
    """How many times better Rust did. Above 1 means Rust won, below 1 means it lost."""
    raise NotImplementedError("which number goes on top depends on higher_is_better")


def results_table(rows: list[dict]) -> str:
    """A Markdown table: HEADER, RULE, then one line per row, joined with newlines."""
    raise NotImplementedError("format each row, one decimal everywhere, and join the lines")
