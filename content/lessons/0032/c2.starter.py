"""Where a head points, from three face landmarks."""
import math

NOSE_TIP = 1
R_EYE_OUTER = 33   # the person's right eye, outer corner
L_EYE_OUTER = 263  # the person's left eye, outer corner
N_POINTS = 478
EPS = 1e-6


def head_pose(face: list[list[float]] | None) -> tuple[float, float, float]:
    """Return (yaw, pitch, roll). Zeros when the face is missing or the eyes coincide.

    eye = distance from R to L (x and y only)
    u = (L - R) / eye, v = (-u.y, u.x), n = nose tip minus the midpoint of R and L
    yaw = dot(n, u) / eye, pitch = dot(n, v) / eye, roll = atan2(L.y - R.y, L.x - R.x)
    """
    raise NotImplementedError("write head_pose")


def turn(face: list[list[float]] | None, limit: float = 0.2) -> str:
    """Return "absent", "left", "right" or "centre"."""
    raise NotImplementedError("write turn")


def lab_step(frame: dict) -> dict:
    """For the live lab: one camera frame in, what your code says about it out."""
    faces = frame.get("faces") or []
    state = turn(faces[0]["landmarks"] if faces else None)
    return {"state": state, "turned": state in ("left", "right")}
