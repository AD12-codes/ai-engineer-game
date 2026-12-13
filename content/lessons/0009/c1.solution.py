SEPARATORS = ["\n\n", "\n", ". ", " "]


def split_recursive(text: str, max_chars: int, separators: list[str]) -> list[str]:
    """Split text into pieces of at most max_chars, preferring the earliest separator."""
    if len(text) <= max_chars:
        return [text]
    if not separators:
        return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]
    sep, rest = separators[0], separators[1:]
    parts = text.split(sep)
    # Put the separator back on every part but the last, so no character is lost.
    parts = [p + sep for p in parts[:-1]] + [parts[-1]]
    pieces: list[str] = []
    for part in parts:
        if not part:
            continue
        if len(part) <= max_chars:
            pieces.append(part)
        else:
            pieces.extend(split_recursive(part, max_chars, rest))
    return pieces
