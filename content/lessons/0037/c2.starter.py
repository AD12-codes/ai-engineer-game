"""Lesson 37, challenge 2: read an OpenAI-style stream back into text.

This is what the OpenAI client, and your load test in lesson 38, do with the
bytes your Rust server sends.
"""
import json


def read_stream(body: str) -> dict:
    """Parse the whole body of a streamed chat completion.

    Returns {"text": str, "pieces": int, "finish_reason": str | None, "done": bool}.
    Raises RuntimeError with the server's message if an event carries an error.
    """
    raise NotImplementedError("split on blank lines, then handle each data: event")
