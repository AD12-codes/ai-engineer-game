"""Where a head points, from three face landmarks."""
import math

NOSE_TIP = 1
R_EYE_OUTER = 33   # the person's right eye, outer corner
L_EYE_OUTER = 263  # the person's left eye, outer corner
N_POINTS = 478
EPS = 1e-6


def head_pose(face: list[list[float]] | None) -> tuple[float, float, float]:
    """Return (yaw, pitch, roll). Zeros when the face is missing or the eyes coincide."""
    if not face or len(face) < N_POINTS:
        return (0.0, 0.0, 0.0)
    r, l, nose = face[R_EYE_OUTER], face[L_EYE_OUTER], face[NOSE_TIP]
    eye = math.hypot(l[0] - r[0], l[1] - r[1])
    if eye < EPS:
        return (0.0, 0.0, 0.0)
    ux, uy = (l[0] - r[0]) / eye, (l[1] - r[1]) / eye
    vx, vy = -uy, ux
    nx, ny = nose[0] - (l[0] + r[0]) / 2, nose[1] - (l[1] + r[1]) / 2
    yaw = (nx * ux + ny * uy) / eye
    pitch = (nx * vx + ny * vy) / eye
    roll = math.atan2(l[1] - r[1], l[0] - r[0])
    return (yaw, pitch, roll)


def turn(face: list[list[float]] | None, limit: float = 0.2) -> str:
    """Return "absent", "left", "right" or "centre"."""
    if not face or len(face) < N_POINTS:
        return "absent"
    yaw = head_pose(face)[0]
    if yaw > limit:
        return "left"
    if yaw < -limit:
        return "right"
    return "centre"


def lab_step(frame: dict) -> dict:
    """For the live lab: one camera frame in, what your code says about it out."""
    faces = frame.get("faces") or []
    state = turn(faces[0]["landmarks"] if faces else None)
    return {"state": state, "turned": state in ("left", "right")}
