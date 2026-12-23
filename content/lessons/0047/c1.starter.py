# Lesson 47, challenge 1: read a ConverseStream and frame it as server-sent events.
# Replace each NotImplementedError with your code. Keep the signatures.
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
    raise NotImplementedError("loop over the events, yield text pieces, yield a Result after the loop")


def sse(name: str, data: dict) -> str:
    """One server-sent event: an event line, a data line, a blank line."""
    raise NotImplementedError("an f-string with two \\n-terminated lines and one more \\n")
