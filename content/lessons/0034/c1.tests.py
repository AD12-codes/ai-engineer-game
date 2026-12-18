from challenge import Prediction, category, count_groups

# Twelve features with mean 0 and std 1, except face_seen, which is nearly always 1.
MODEL = {"mean": [0.0] * 11 + [0.9], "std": [1.0] * 11 + [0.5]}
LABELS = ["focused", "away", "down", "slouch", "absent"]


def row(label, face_seen=1.0, **changes):
    features = [0.0] * 11 + [face_seen]
    for index, value in changes.items():
        features[int(index[1:])] = value  # f2=4.5 sets feature 2
    return {"features": features, "label": label}


def pred(label, confidence=0.9):
    rest = (1.0 - confidence) / 4
    return Prediction(label, confidence, [confidence if name == label else rest for name in LABELS])


def test_a_correct_frame_is_ok():
    """When the student agrees with the teacher the category is "ok", whatever else is true."""
    got = category(row("away", face_seen=0.0, f2=9.0), pred("away", 0.3), MODEL, "down", "low")
    assert got == "ok", f"the prediction matches the label: expected 'ok', got {got!r}"


def test_no_face_but_the_teacher_saw_a_person():
    """face_seen 0.0 with a label other than absent is landmarks_failed."""
    got = category(row("away", face_seen=0.0), pred("absent"), MODEL, None, "high")
    assert got == "landmarks_failed", f"expected 'landmarks_failed', got {got!r}"


def test_no_face_and_the_teacher_said_absent_is_not_a_landmark_failure():
    """face_seen 0.0 with the label absent is what an empty frame should look like, so rule 1 does not fire."""
    got = category(row("absent", face_seen=0.0), pred("away"), MODEL, None, "high")
    assert got != "landmarks_failed", "the teacher said 'absent', so the missing face is expected, not a failure"
    assert got == "geometry_gap", f"face_seen z is -1.8, which is not beyond FAR: expected 'geometry_gap', got {got!r}"


def test_your_hand_label_disagrees_with_the_teacher():
    """A hand label that differs from the teacher's is teacher_wrong; no hand label, or the same one, is not."""
    got = category(row("slouch"), pred("focused"), MODEL, "focused", "high")
    assert got == "teacher_wrong", f"expected 'teacher_wrong', got {got!r}"
    for hand in (None, "slouch"):
        got = category(row("slouch"), pred("focused"), MODEL, hand, "high")
        assert got == "geometry_gap", f"hand={hand!r}: expected 'geometry_gap', got {got!r}"


def test_a_feature_far_outside_training():
    """A z-score beyond 3 in either direction is not_in_training_data."""
    for value in (4.5, -4.5):
        got = category(row("away", f2=value), pred("down"), MODEL, None, "high")
        assert got == "not_in_training_data", f"feature 2 at {value}: expected 'not_in_training_data', got {got!r}"
    got = category(row("away", f2=2.5), pred("down"), MODEL, None, "high")
    assert got == "geometry_gap", f"a z-score of 2.5 is not beyond FAR: expected 'geometry_gap', got {got!r}"


def test_an_unsure_student_or_an_unsure_teacher():
    """Top two probabilities within 0.2, or a teacher confidence of low, is borderline_pose."""
    unsure = Prediction("focused", 0.45, [0.45, 0.40, 0.05, 0.05, 0.05])
    got = category(row("away"), unsure, MODEL, None, "high")
    assert got == "borderline_pose", f"probabilities 0.45 and 0.40: expected 'borderline_pose', got {got!r}"
    got = category(row("away"), pred("focused", 0.9), MODEL, None, "low")
    assert got == "borderline_pose", f"teacher confidence low: expected 'borderline_pose', got {got!r}"
    got = category(row("away"), pred("focused", 0.9), MODEL, None, "medium")
    assert got == "geometry_gap", f"confident student, medium teacher: expected 'geometry_gap', got {got!r}"


def test_the_first_rule_wins():
    """A frame that fits several rules gets the earliest one in the list."""
    unsure = Prediction("absent", 0.45, [0.05, 0.40, 0.05, 0.05, 0.45])
    got = category(row("away", face_seen=0.0, f2=9.0), unsure, MODEL, "down", "low")
    assert got == "landmarks_failed", f"fits every rule: expected the first, 'landmarks_failed', got {got!r}"
    got = category(row("away", f2=9.0), unsure, MODEL, "down", "low")
    assert got == "teacher_wrong", f"fits rules 2 to 4: expected 'teacher_wrong', got {got!r}"
    got = category(row("away", f2=9.0), unsure, MODEL, None, "low")
    assert got == "not_in_training_data", f"fits rules 3 and 4: expected 'not_in_training_data', got {got!r}"


def test_count_groups_orders_the_work():
    """Groups come back biggest first, equal counts by name, and "ok" is left out."""
    cats = ["ok", "geometry_gap", "teacher_wrong", "ok", "geometry_gap", "borderline_pose", "ok"]
    got = count_groups(cats)
    want = [("geometry_gap", 2), ("borderline_pose", 1), ("teacher_wrong", 1)]
    assert [tuple(pair) for pair in got] == want, f"expected {want}, got {got}"
    assert count_groups(["ok", "ok"]) == [], f"no wrong frames: expected [], got {count_groups(['ok', 'ok'])}"
