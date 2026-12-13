"""Lesson 30, challenge 1: trace spans by hand, the tree that @observe builds.

Reference solution.
"""
import functools
from collections.abc import Callable


class Tracer:
    def __init__(self, clock: Callable[[], float]) -> None:
        self.clock = clock            # returns "now"; injected so tests control time
        self.spans: list[dict] = []   # every span, in the order it was started
        self._stack: list[dict] = []  # the spans that are open right now, outermost first

    def current(self) -> dict | None:
        """The innermost open span, or None."""
        return self._stack[-1] if self._stack else None

    def update_current(self, **fields) -> None:
        """Attach data to the innermost open span, e.g. update_current(usage={"input": 100, "output": 20})."""
        self._stack[-1].update(fields)

    def start(self, name: str, as_type: str = "span") -> dict:
        """Open a span as a child of the current one and return it."""
        parent = self.current()
        span = {
            "id": len(self.spans) + 1,
            "parent": parent["id"] if parent else None,
            "name": name,
            "type": as_type,
            "start": self.clock(),
            "end": None,
            "duration": None,
            "usage": None,
            "error": None,
        }
        self.spans.append(span)
        self._stack.append(span)
        return span

    def end(self, span: dict, error: str | None = None) -> None:
        """Close a span: record end, duration and error, and pop it off the stack."""
        span["end"] = self.clock()
        span["duration"] = span["end"] - span["start"]
        span["error"] = error
        self._stack.pop()


def observe(tracer: Tracer, name: str, as_type: str = "span"):
    """A decorator factory: observe(tracer, name, as_type)(fn) returns fn wrapped in a span."""
    def decorator(fn):
        @functools.wraps(fn)  # keep fn's name and docstring on the wrapper
        def wrapped(*args, **kwargs):
            span = tracer.start(name, as_type)
            try:
                result = fn(*args, **kwargs)
            except Exception as exc:
                tracer.end(span, error=f"{type(exc).__name__}: {exc}")
                raise  # the same exception carries on to the caller
            tracer.end(span)
            return result

        return wrapped

    return decorator


def token_totals(spans: list[dict]) -> dict:
    """Sum the usage of all spans that have one: {"input": ..., "output": ...}."""
    totals = {"input": 0, "output": 0}
    for span in spans:
        if span["usage"] is not None:
            totals["input"] += span["usage"]["input"]
            totals["output"] += span["usage"]["output"]
    return totals
