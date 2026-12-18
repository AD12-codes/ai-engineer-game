"""Lesson 31, challenge 2: a held thumbs-up, from 21 hand landmarks. No model: this is geometry.

Replace each NotImplementedError with your code. Keep the names and signatures.
"""
import math

WRIST = 0
THUMB_MCP, THUMB_IP, THUMB_TIP = 2, 3, 4
MIDDLE_MCP = 9
FINGERS = [(6, 8), (10, 12), (14, 16), (18, 20)]  # (PIP joint, tip) of index, middle, ring, little


def is_thumbs_up(landmarks: list[list[float]]) -> bool:
    """True when the thumb points up the image and the four fingers are curled."""
    raise NotImplementedError("21 points, thumb tip above IP above MCP by a margin, four tips nearer the wrist than their PIP")


class HoldDetector:
    def __init__(self, hold_ms: int = 1000, gap_ms: int = 500):
        self.hold_s = hold_ms / 1000
        self.gap_s = gap_ms / 1000  # a thumb unseen for longer than this has been released
        self.since: float | None = None    # when this hold began
        self.last_up: float | None = None  # the last time the thumb was seen up
        self.fired = False                 # has this hold already returned "confirm"?

    def feed(self, t: float, up: bool) -> str:
        """Take one frame. Return "none", "thumbs_up" or "confirm"."""
        raise NotImplementedError("release after a long gap first, then start or continue the hold, confirm once")


# ---- for the live lab: already written, do not change -----------------------
_detector = HoldDetector()


def lab_reset() -> None:
    """Called at the start of every lab step: forget any hold from the step before."""
    global _detector
    _detector = HoldDetector()


def lab_step(frame: dict) -> str:
    """Called by the live lab for every camera frame. Any hand in the frame may give the thumbs-up."""
    up = any(is_thumbs_up(hand.get("landmarks", [])) for hand in frame.get("hands", []))
    return _detector.feed(frame["t"], up)
