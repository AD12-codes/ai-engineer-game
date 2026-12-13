import json


def same_dimensions(vectors: list[list[float]]) -> bool:
    """True when every vector is as long as the first one (and for an empty list)."""
    return all(len(vector) == len(vectors[0]) for vector in vectors)


def summarise(json_text: str) -> tuple[int, int]:
    """Return (number of records, dimensions), or raise ValueError for a bad file."""
    records = json.loads(json_text)
    if not records:
        raise ValueError("no records in file")
    expected = len(records[0]["vector"])
    for record in records:
        if len(record["vector"]) != expected:
            raise ValueError(
                f"record {record['id']} has {len(record['vector'])} dimensions, expected {expected}"
            )
    return len(records), expected
