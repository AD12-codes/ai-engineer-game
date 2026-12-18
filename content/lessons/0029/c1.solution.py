"""Lesson 29, challenge 1: decide where a spoken turn starts and ends, from loudness alone. Reference solution."""
import math


def rms(samples: list[int]) -> float:
    """Root mean square: the loudness of one frame. 0.0 for an empty frame."""
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples))


class Endpointer:
    def __init__(self, threshold: float = 500.0, min_speech_ms: int = 200,
                 hangover_ms: int = 600, frame_ms: int = 20):
        self.threshold = threshold
        self.start_frames = min_speech_ms // frame_ms  # loud frames in a row that start a turn
        self.end_frames = hangover_ms // frame_ms      # quiet frames in a row that end one
        self.in_turn = False
        self.loud = 0   # loud frames in a row, counted while outside a turn
        self.quiet = 0  # quiet frames in a row, counted while inside a turn

    def feed(self, samples: list[int]) -> str:
        """Take one frame. Return "silence", "speech" or "end_of_turn"."""
        loud = rms(samples) >= self.threshold
        if not self.in_turn:
            self.loud = self.loud + 1 if loud else 0
            if self.loud < self.start_frames:
                return "silence"
            self.in_turn, self.loud, self.quiet = True, 0, 0
            return "speech"
        self.quiet = 0 if loud else self.quiet + 1
        if self.quiet < self.end_frames:
            return "speech"
        self.in_turn, self.quiet = False, 0
        return "end_of_turn"


# ---- for the live lab: already written, do not change -----------------------
_endpointer = Endpointer()


def lab_reset() -> None:
    """Called at the start of every lab step: begin with a fresh endpointer."""
    global _endpointer
    _endpointer = Endpointer()


def lab_step(frame: dict) -> str:
    """Called by the live lab for every 20 ms microphone frame."""
    return _endpointer.feed(frame.get("samples", []))
