"""Lesson 37, challenge 2: read an OpenAI-style stream back into text."""
import json

PREFIX = "data: "


def read_stream(body: str) -> dict:
    """Parse the whole body of a streamed chat completion.

    Returns {"text": str, "pieces": int, "finish_reason": str | None, "done": bool}.
    Raises RuntimeError with the server's message if an event carries an error.
    """
    text = ""
    pieces = 0
    finish_reason = None
    done = False
    for event in body.split("\n\n"):
        if not event.startswith(PREFIX):
            continue  # an empty part, or a comment such as ": keep-alive"
        payload = event[len(PREFIX):]
        if payload == "[DONE]":
            done = True
            break
        chunk = json.loads(payload)
        if "error" in chunk:
            raise RuntimeError(chunk["error"]["message"])
        choice = chunk["choices"][0]
        content = choice["delta"].get("content")
        if content:
            text += content
            pieces += 1
        if choice.get("finish_reason") is not None:
            finish_reason = choice["finish_reason"]
    return {"text": text, "pieces": pieces, "finish_reason": finish_reason, "done": done}
