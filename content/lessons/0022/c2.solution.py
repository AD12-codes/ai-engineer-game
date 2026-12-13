HEADER = "| Task | Python | Rust | Speed-up |"
RULE = "| --- | --- | --- | --- |"


def speed_up(python: float, rust: float, higher_is_better: bool = False) -> float:
    """How many times better Rust did. Above 1 means Rust won, below 1 means it lost."""
    if higher_is_better:
        return rust / python
    return python / rust


def results_table(rows: list[dict]) -> str:
    """A Markdown table: HEADER, RULE, then one line per row, joined with newlines."""
    lines = [HEADER, RULE]
    for row in rows:
        ratio = speed_up(row["python"], row["rust"], row.get("higher_is_better", False))
        lines.append(f"| {row['task']} | {row['python']:.1f} | {row['rust']:.1f} | {ratio:.1f}x |")
    return "\n".join(lines)
