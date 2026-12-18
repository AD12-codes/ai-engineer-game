"""Lesson 39, challenge 1: a gate that opens when you look and closes when you leave."""
import math

NOSE_TIP, RIGHT_EYE_OUTER, LEFT_EYE_OUTER = 1, 33, 263
MAX_YAW = 0.25


class AttentionGate:
    """Opens after open_after_ms of "focused" without a break. Closes after close_after_ms of anything else."""

    def __init__(self, open_after_ms: int = 500, close_after_ms: int = 2000):
        self.open_after_ms = open_after_ms
        self.close_after_ms = close_after_ms
        self.is_open = False
        self.since: float | None = None  # when the run that could flip the gate began

    def feed(self, t: float, state: str | None) -> str:
        """t is seconds on a steady clock. state is a label, or None when unknown. Returns "open" or "closed"."""
        focused = state == "focused"
        if focused == self.is_open:
            self.since = None  # the reading agrees with the gate: nothing is pending
        else:
            if self.since is None:
                self.since = t
            limit_ms = self.close_after_ms if self.is_open else self.open_after_ms
            if (t - self.since) * 1000 >= limit_ms - 1e-6:
                self.is_open = not self.is_open
                self.since = None
        return "open" if self.is_open else "closed"


# ---- Given: the adapter for the live lab. You do not need to change it. ----

def yaw(landmarks: list) -> float | None:
    """How far the nose sits to one side of the midpoint of the eyes, in eye distances. None if unusable."""
    if len(landmarks) <= LEFT_EYE_OUTER:
        return None
    nose, right, left = landmarks[NOSE_TIP], landmarks[RIGHT_EYE_OUTER], landmarks[LEFT_EYE_OUTER]
    eye = math.hypot(left[0] - right[0], left[1] - right[1])
    if eye < 1e-6:
        return None
    ux, uy = (left[0] - right[0]) / eye, (left[1] - right[1]) / eye
    nx, ny = nose[0] - (left[0] + right[0]) / 2, nose[1] - (left[1] + right[1]) / 2
    return (nx * ux + ny * uy) / eye


def looking(frame: dict) -> str | None:
    """Gives "focused" when the first face points at the camera, "away" when it is turned, None with no face."""
    faces = frame.get("faces") or []
    if not faces:
        return None
    turn = yaw(faces[0].get("landmarks") or [])
    if turn is None:
        return None
    return "focused" if abs(turn) < MAX_YAW else "away"


_gate = None


def lab_step(frame: dict) -> str:
    """Called by the live lab for every camera frame. One gate lives for the whole lab."""
    global _gate
    if _gate is None:
        _gate = AttentionGate()
    return _gate.feed(frame["t"], looking(frame))
