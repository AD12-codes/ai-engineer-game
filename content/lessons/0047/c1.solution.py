import json
from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    text: str
    input_tokens: int
    output_tokens: int


class StreamError(Exception):
    """The model failed in the middle of a stream."""


def read_stream(events) -> Iterator[str | Result]:
    """Yield each piece of text as it arrives, then one Result at the end."""
    pieces: list[str] = []
    usage = {"inputTokens": 0, "outputTokens": 0}
    for event in events:
        if "contentBlockDelta" in event:
            piece = event["contentBlockDelta"]["delta"].get("text", "")
            if piece:
                pieces.append(piece)
                yield piece
        elif "metadata" in event:
            usage = event["metadata"]["usage"]
        elif "modelStreamErrorException" in event:
            raise StreamError(event["modelStreamErrorException"]["message"])
    yield Result("".join(pieces), usage["inputTokens"], usage["outputTokens"])


def sse(name: str, data: dict) -> str:
    """One server-sent event: an event line, a data line, a blank line."""
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"
