"""Lesson 37, challenge 2: latest wins. A one-slot mailbox, and what a slow model answers."""


class Mailbox:
    """Holds at most one item: the newest."""

    def __init__(self) -> None:
        self.dropped = 0
        self._item = None
        self._full = False

    def put(self, item) -> None:
        """Store item. An item that was still waiting is overwritten and counted as dropped."""
        if self._full:
            self.dropped += 1
        self._item = item
        self._full = True

    def take(self):
        """Return the waiting item and empty the mailbox, or None if it is empty."""
        item = self._item
        self._item = None
        self._full = False
        return item


def serve(arrivals: list[tuple[int, int]], service_ms: int) -> tuple[list[tuple[int, int]], int]:
    """arrivals: (arrived_ms, seq) in time order. Returns ([(seq, finished_ms), ...], dropped)."""
    box = Mailbox()
    answers = []
    free_at = 0  # when the worker finishes what it is doing
    i = 0
    while i < len(arrivals):
        arrived, seq = arrivals[i]
        i += 1
        box.put(seq)
        start = max(free_at, arrived)  # idle: start now. Busy: start when free.
        # Everything that arrived by then has overwritten the slot.
        while i < len(arrivals) and arrivals[i][0] <= start:
            box.put(arrivals[i][1])
            i += 1
        free_at = start + service_ms
        answers.append((box.take(), free_at))
    return answers, box.dropped
