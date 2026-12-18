import random

from challenge import HoldDetector, is_thumbs_up, lab_reset, lab_step


def make_hand(thumb="up", fingers="curled", size=0.2, cx=0.5, cy=0.7):
    """Made-up landmarks: 21 [x, y, z] points, y growing downward, wrist at (cx, cy).

    thumb: "up", "side" or "down". fingers: "curled" or "open". size: wrist to middle knuckle.
    """
    points = [[cx, cy, 0.0] for _ in range(21)]
    dy = {"up": -1.0, "side": 0.0, "down": 1.0}[thumb]
    dx = 1.0 if thumb == "side" else 0.0
    for n, index in enumerate([1, 2, 3, 4], start=1):  # the thumb: four points in a line
        points[index] = [cx - 0.3 * size + dx * 0.3 * size * n, cy - 0.5 * size + dy * 0.3 * size * n, 0.0]
    for finger, mcp in enumerate([5, 9, 13, 17]):  # four fingers, side by side
        x = cx + 0.2 * size * (finger - 1)
        reach = [1.0, 1.4, 1.2, 1.05] if fingers == "curled" else [1.0, 1.4, 1.7, 1.9]
        for joint, r in enumerate(reach):  # MCP, PIP, DIP, tip: distance above the wrist
            points[mcp + joint] = [x, cy - size * r, 0.0]
    return points


def jitter(points, rng, sd):
    """What a camera does to landmarks: every coordinate shakes a little from frame to frame."""
    return [[x + rng.gauss(0, sd), y + rng.gauss(0, sd), z] for x, y, z in points]


def feed_all(detector, frames):
    """frames: (t, up) pairs. Times in the tests are multiples of 1/8 s, so the float sums are exact."""
    return [detector.feed(t, up) for t, up in frames]


def test_thumb_up_with_curled_fingers_is_a_thumbs_up():
    """The shape itself: thumb pointing up the image, four fingertips tucked in."""
    assert is_thumbs_up(make_hand("up", "curled")) is True, "thumb up and fingers curled must be True"


def test_other_shapes_are_not_a_thumbs_up():
    """An open palm, a sideways thumb and a thumbs-down are all False."""
    assert is_thumbs_up(make_hand("up", "open")) is False, "an open palm has its fingertips far from the wrist: False"
    assert is_thumbs_up(make_hand("side", "curled")) is False, "a fist with the thumb sideways is not a thumbs-up"
    assert is_thumbs_up(make_hand("down", "curled")) is False, "y grows downward: a larger y for the tip is a thumbs-DOWN"


def test_anything_but_21_points_is_false():
    """A missing or broken hand must give False, not an IndexError."""
    assert is_thumbs_up([]) is False, "no landmarks: False"
    assert is_thumbs_up(make_hand()[:20]) is False, "20 points is not a hand: False"


def test_hand_size_and_position_do_not_matter():
    """The margin scales with the hand, so near, far and off-centre hands all work."""
    assert is_thumbs_up(make_hand("up", "curled", size=0.05)) is True, "a small, far-away hand is still a thumbs-up"
    assert is_thumbs_up(make_hand("up", "curled", size=0.4)) is True, "a large, close hand is still a thumbs-up"
    assert is_thumbs_up(make_hand("up", "curled", size=0.15, cx=0.2, cy=0.9)) is True, "the hand may be anywhere in the picture"
    assert is_thumbs_up(make_hand("up", "open", size=0.05)) is False, "a small open palm is still not a thumbs-up"


def test_thumb_must_clear_the_margin():
    """A thumb tip only just above its joint is not enough: it must be above by more than the margin."""
    hand = make_hand("up", "curled", size=0.2)        # the margin is 0.1 * 0.2 = 0.02
    hand[4][1] = hand[3][1] - 0.01                    # tip above the IP joint by only 0.01
    assert is_thumbs_up(hand) is False, "tip above the IP joint by 0.01 with a margin of 0.02 must be False"
    hand = make_hand("up", "curled", size=0.2)
    hand[3][1] = hand[2][1] - 0.01                    # IP above the MCP joint by only 0.01
    assert is_thumbs_up(hand) is False, "both thumb steps need the margin, the IP-above-MCP one too"


def test_one_open_finger_spoils_it():
    """All four fingers must be curled, not most of them."""
    hand = make_hand("up", "curled")
    hand[8] = [hand[8][0], 0.7 - 0.2 * 1.9, 0.0]      # stretch the index fingertip out
    assert is_thumbs_up(hand) is False, "with the index finger extended this is not a thumbs-up"


def test_shape_survives_camera_jitter():
    """Landmarks shake by 0.01 or so per frame. A clear thumbs-up stays one, a palm never becomes one."""
    rng = random.Random(31)
    thumbs = sum(is_thumbs_up(jitter(make_hand("up", "curled", size=0.25), rng, 0.01)) for _ in range(200))
    palms = sum(is_thumbs_up(jitter(make_hand("up", "open", size=0.25), rng, 0.01)) for _ in range(200))
    assert thumbs >= 190, f"expected at least 190 of 200 shaky thumbs-ups to be recognised, got {thumbs}"
    assert palms == 0, f"a shaky open palm must never look like a thumbs-up, got {palms} of 200"


def test_confirm_after_one_second_exactly_once():
    """"confirm" comes on the first frame at or after hold_ms, and never again in the same hold."""
    got = feed_all(HoldDetector(), [(n / 8, True) for n in range(24)])
    assert got.count("confirm") == 1, f"one hold gives exactly one 'confirm', got {got.count('confirm')}"
    assert got.index("confirm") == 8, f"the hold began at 0.0, so the frame at 1.0 s (index 8) confirms; got index {got.index('confirm')}"
    assert set(got[:8]) == {"thumbs_up"} and set(got[9:]) == {"thumbs_up"}, f"every other frame of the hold is 'thumbs_up', got {got!r}"


def test_a_flash_never_confirms():
    """A quarter of a second of thumb is forgotten once the gap has passed."""
    frames = [(n / 8, n in (1, 2)) for n in range(17)]
    got = feed_all(HoldDetector(), frames)
    assert "confirm" not in got, f"a flash of two frames must not confirm, got {got!r}"
    assert got[0] == "none", f"before any thumb the state is 'none', got {got[0]!r}"
    assert got[2] == "thumbs_up", f"while the thumb is up the state is 'thumbs_up', got {got[2]!r}"
    assert got[4] == "thumbs_up", f"0.25 s after the thumb was last seen the hold is still on (gap is 0.5 s), got {got[4]!r}"
    assert got[8] == "none", f"0.75 s after the thumb was last seen the hold is over, got {got[8]!r}"


def test_a_dropped_frame_does_not_reset_the_hold():
    """One frame without the thumb, inside the gap, changes nothing."""
    got = feed_all(HoldDetector(), [(n / 8, n != 4) for n in range(12)])
    assert got.count("confirm") == 1 and got.index("confirm") == 8, (
        f"the hold began at 0.0 and survives the miss at 0.5 s, so it confirms at 1.0 s (index 8); got {got!r}")


def test_a_new_hold_can_confirm_again():
    """After a real release, the detector starts from zero and can fire a second time."""
    frames = [(n / 8, n <= 10 or n >= 21) for n in range(40)]
    got = feed_all(HoldDetector(), frames)
    confirms = [n for n, value in enumerate(got) if value == "confirm"]
    assert confirms == [8, 29], f"first hold confirms at index 8; the second began at index 21 and confirms at 29; got {confirms!r}"
    assert got[20] == "none", f"between the holds the state is 'none', got {got[20]!r}"


def test_time_is_measured_not_frames():
    """Thirty frames in half a second are still half a second; four frames over 1.125 s are enough."""
    fast = feed_all(HoldDetector(), [(n / 64, True) for n in range(33)])
    assert "confirm" not in fast, "33 frames spanning 0.5 s must not confirm: count seconds, not frames"
    slow = feed_all(HoldDetector(), [(0.0, True), (0.375, True), (0.75, True), (1.125, True)])
    assert slow == ["thumbs_up", "thumbs_up", "thumbs_up", "confirm"], f"sparse frames 0.375 s apart keep the hold alive, got {slow!r}"


def test_a_long_silence_is_a_release_even_if_the_thumb_is_back():
    """If the camera stalls for longer than the gap, the old hold is gone: the thumb starts a new one."""
    frames = [(0.0, True), (0.25, True), (1.5, True), (1.875, True), (2.25, True), (2.625, True)]
    got = feed_all(HoldDetector(), frames)
    want = ["thumbs_up"] * 5 + ["confirm"]
    assert got == want, f"nothing was seen from 0.25 to 1.5 s, so the hold restarts at 1.5 and confirms at 2.625; got {got!r}"


def test_settings_are_honoured():
    """hold_ms and gap_ms can be changed."""
    quick = feed_all(HoldDetector(hold_ms=500), [(n / 8, True) for n in range(6)])
    assert quick.index("confirm") == 4, f"with hold_ms=500 the frame at 0.5 s confirms, got {quick!r}"
    strict = feed_all(HoldDetector(gap_ms=125), [(0.0, True), (0.25, False), (0.5, True), (1.25, True)])
    assert "confirm" not in strict, f"with gap_ms=125 the miss at 0.25 s releases the hold, got {strict!r}"


def test_lab_step_runs_on_camera_frames():
    """The lab adapter survives empty frames, confirms a held thumb, and lab_reset forgets a hold."""
    thumb = {"handedness": "Right", "landmarks": make_hand("up", "curled")}
    palm = {"handedness": "Left", "landmarks": make_hand("up", "open")}
    lab_reset()
    assert lab_step({"t": 0.0, "hands": []}) == "none", "no hand in the frame is 'none'"
    assert lab_step({"t": 0.125, "hands": [palm]}) == "none", "an open palm is 'none'"
    got = [lab_step({"t": 0.25 + n / 8, "hands": [palm, thumb]}) for n in range(9)]
    assert got[-1] == "confirm", f"either hand may give the thumbs-up; held for a second it confirms, got {got!r}"
    lab_reset()
    assert lab_step({"t": 2.0, "hands": []}) == "none", "after lab_reset the old hold is forgotten"
