"""Lesson 31, challenge 2: a held thumbs-up, from 21 hand landmarks. No model: this is geometry. Reference solution."""
import math

WRIST = 0
THUMB_MCP, THUMB_IP, THUMB_TIP = 2, 3, 4
MIDDLE_MCP = 9
FINGERS = [(6, 8), (10, 12), (14, 16), (18, 20)]  # (PIP joint, tip) of index, middle, ring, little


def is_thumbs_up(landmarks: list[list[float]]) -> bool:
    """True when the thumb points up the image and the four fingers are curled."""
    if len(landmarks) != 21:
        return False

    def dist(a: int, b: int) -> float:
        return math.hypot(landmarks[a][0] - landmarks[b][0], landmarks[a][1] - landmarks[b][1])

    margin = 0.1 * dist(WRIST, MIDDLE_MCP)  # scales with how big the hand is in the picture
    y = [point[1] for point in landmarks]    # y grows downward, so "above" means a smaller y
    thumb_up = y[THUMB_TIP] < y[THUMB_IP] - margin and y[THUMB_IP] < y[THUMB_MCP] - margin
    curled = all(dist(tip, WRIST) < dist(pip, WRIST) for pip, tip in FINGERS)
    return thumb_up and curled


class HoldDetector:
    def __init__(self, hold_ms: int = 1000, gap_ms: int = 500):
        self.hold_s = hold_ms / 1000
        self.gap_s = gap_ms / 1000  # a thumb unseen for longer than this has been released
        self.since: float | None = None    # when this hold began
        self.last_up: float | None = None  # the last time the thumb was seen up
        self.fired = False                 # has this hold already returned "confirm"?

    def feed(self, t: float, up: bool) -> str:
        """Take one frame. Return "none", "thumbs_up" or "confirm"."""
        if self.last_up is not None and t - self.last_up > self.gap_s:
            self.since, self.last_up, self.fired = None, None, False  # released
        if up:
            if self.since is None:
                self.since = t
            self.last_up = t
            if not self.fired and t - self.since >= self.hold_s:
                self.fired = True
                return "confirm"
        return "thumbs_up" if self.since is not None else "none"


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
