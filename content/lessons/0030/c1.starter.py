"""Lesson 30, challenge 1: trace spans by hand, the tree that @observe builds.

Write Tracer.start, Tracer.end, observe and token_totals.
"""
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
        raise NotImplementedError("build the span dict, append it to self.spans, push it on self._stack")

    def end(self, span: dict, error: str | None = None) -> None:
        """Close a span: record end, duration and error, and pop it off the stack."""
        raise NotImplementedError("read the clock, fill in end, duration and error, pop the stack")


def observe(tracer: Tracer, name: str, as_type: str = "span"):
    """A decorator factory: observe(tracer, name, as_type)(fn) returns fn wrapped in a span."""
    raise NotImplementedError("return a decorator that returns a wrapped function")


def token_totals(spans: list[dict]) -> dict:
    """Sum the usage of all spans that have one: {"input": ..., "output": ...}."""
    raise NotImplementedError("add up span['usage'] where it is not None")
