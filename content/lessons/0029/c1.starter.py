"""Lesson 29, challenge 1: decide where a spoken turn starts and ends, from loudness alone.

Replace each NotImplementedError with your code. Keep the names and signatures.
"""
import math


def rms(samples: list[int]) -> float:
    """Root mean square: the loudness of one frame. 0.0 for an empty frame."""
    raise NotImplementedError("square each sample, take the mean, take the square root")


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
        raise NotImplementedError("two states: outside a turn count loud frames, inside count quiet ones")


# ---- for the live lab: already written, do not change -----------------------
_endpointer = Endpointer()


def lab_reset() -> None:
    """Called at the start of every lab step: begin with a fresh endpointer."""
    global _endpointer
    _endpointer = Endpointer()


def lab_step(frame: dict) -> str:
    """Called by the live lab for every 20 ms microphone frame."""
    return _endpointer.feed(frame.get("samples", []))
