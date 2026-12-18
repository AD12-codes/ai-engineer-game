import math

from challenge import head_pose, lab_step, turn


def make_face(nose, r_eye, l_eye):
    """478 points; only the three the kata reads are placed with care."""
    face = [[0.5, 0.5, 0.0] for _ in range(478)]
    face[1] = [nose[0], nose[1], -0.05]
    face[33] = [r_eye[0], r_eye[1], 0.0]
    face[263] = [l_eye[0], l_eye[1], 0.0]
    return face


FRONT = make_face((0.5, 0.5), (0.4, 0.4), (0.6, 0.4))
LEFT = make_face((0.56, 0.5), (0.4, 0.4), (0.6, 0.4))
RIGHT = make_face((0.44, 0.5), (0.4, 0.4), (0.6, 0.4))


def close(got, want, tol=1e-9):
    return all(abs(g - w) <= tol for g, w in zip(got, want))


def test_facing_the_camera():
    """Nose straight below the midpoint of level eyes gives yaw 0, pitch 0.5, roll 0."""
    got = head_pose(FRONT)
    assert len(got) == 3, f"expected three numbers (yaw, pitch, roll), got {got!r}"
    assert close(got, (0.0, 0.5, 0.0)), f"expected (0.0, 0.5, 0.0), got {got}"


def test_yaw_has_a_sign():
    """The nose sliding towards the person's left eye gives positive yaw, towards the right eye negative."""
    left, right = head_pose(LEFT)[0], head_pose(RIGHT)[0]
    assert abs(left - 0.3) < 1e-9, f"nose 0.06 towards L with eye 0.2: expected yaw 0.3, got {left}"
    assert abs(right + 0.3) < 1e-9, f"nose 0.06 towards R with eye 0.2: expected yaw -0.3, got {right}"


def test_moving_the_chair_changes_nothing():
    """Shifting and shrinking every landmark leaves yaw, pitch and roll the same."""
    moved = [[0.3 + 0.5 * p[0], 0.1 + 0.5 * p[1], p[2]] for p in LEFT]
    got, want = head_pose(moved), head_pose(LEFT)
    assert close(got, want), f"expected {want} after shift and scale, got {got}. Divide by the eye distance."


def test_a_tilted_head_only_changes_roll():
    """Rotating the face by 20 degrees in the image changes roll to 20 degrees and leaves yaw and pitch alone."""
    angle = math.radians(20)

    def rotate(p):
        x, y = p[0] - 0.5, p[1] - 0.5
        return [0.5 + x * math.cos(angle) - y * math.sin(angle), 0.5 + x * math.sin(angle) + y * math.cos(angle), p[2]]

    yaw, pitch, roll = head_pose([rotate(p) for p in LEFT])
    assert abs(roll - angle) < 1e-9, f"expected roll {angle:.4f} radians, got {roll}"
    assert abs(yaw - 0.3) < 1e-9 and abs(pitch - 0.5) < 1e-9, (
        f"expected yaw 0.3 and pitch 0.5 on a tilted head, got yaw {yaw} and pitch {pitch}. Measure along u and v.")


def test_missing_faces_give_zeros():
    """None, a short list, and two eyes on the same spot all give (0.0, 0.0, 0.0) without raising."""
    same_spot = make_face((0.5, 0.5), (0.5, 0.5), (0.5, 0.5))
    for name, face in [("None", None), ("an empty list", []), ("ten points", FRONT[:10]), ("coincident eyes", same_spot)]:
        got = head_pose(face)
        assert tuple(got) == (0.0, 0.0, 0.0), f"{name}: expected (0.0, 0.0, 0.0), got {got}"


def test_turn_names_the_direction():
    """turn gives centre, left, right and absent for the four obvious cases."""
    got = [turn(FRONT), turn(LEFT), turn(RIGHT), turn(None), turn(FRONT[:10])]
    want = ["centre", "left", "right", "absent", "absent"]
    assert got == want, f"expected {want}, got {got}"


def test_turn_respects_the_limit():
    """A yaw of 0.3 is centre with limit 0.5 and left with limit 0.1."""
    assert turn(LEFT, limit=0.5) == "centre", f"yaw 0.3 with limit 0.5: expected 'centre', got {turn(LEFT, limit=0.5)!r}"
    assert turn(LEFT, limit=0.1) == "left", f"yaw 0.3 with limit 0.1: expected 'left', got {turn(LEFT, limit=0.1)!r}"


def test_the_lab_adapter_runs_on_your_code():
    """lab_step handles a frame with no face and a frame with a turned face."""
    empty = lab_step({"t": 0.0, "faces": []})
    assert empty == {"state": "absent", "turned": False}, f"no face: expected absent and not turned, got {empty}"
    turned = lab_step({"t": 0.1, "faces": [{"landmarks": RIGHT, "blendshapes": {}}]})
    assert turned == {"state": "right", "turned": True}, f"turned face: expected right and turned, got {turned}"
