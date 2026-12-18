"""Lesson 37, challenge 2: latest wins. A one-slot mailbox, and what a slow model answers."""


class Mailbox:
    """Holds at most one item: the newest."""

    def __init__(self) -> None:
        self.dropped = 0
        raise NotImplementedError("decide how to remember the waiting item, and whether there is one")

    def put(self, item) -> None:
        """Store item. An item that was still waiting is overwritten and counted as dropped."""
        raise NotImplementedError("count a drop if something was waiting")

    def take(self):
        """Return the waiting item and empty the mailbox, or None if it is empty."""
        raise NotImplementedError("hand it over and forget it")


def serve(arrivals: list[tuple[int, int]], service_ms: int) -> tuple[list[tuple[int, int]], int]:
    """arrivals: (arrived_ms, seq) in time order. Returns ([(seq, finished_ms), ...], dropped)."""
    raise NotImplementedError("track when the worker is free; put everything that arrived by then, take one")
