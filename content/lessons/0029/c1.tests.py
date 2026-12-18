from challenge import Endpointer, lab_reset, lab_step, rms

LOUD = [3000, -3000] * 160   # rms 3000: speech
QUIET = [40, -40] * 160      # rms 40: a quiet room


def feed_all(endpointer, frames):
    return [endpointer.feed(frame) for frame in frames]


def test_rms_of_known_frames():
    """rms squares, averages and takes the root, so the sign of a sample does not matter."""
    assert abs(rms([3, 4]) - 3.5355339059327378) < 1e-9, f"rms([3, 4]) is sqrt((9 + 16) / 2) = 3.5355..., got {rms([3, 4])!r}"
    assert rms(LOUD) == 3000.0, f"a frame of +3000 and -3000 has rms 3000.0, got {rms(LOUD)!r}"
    assert rms([-7]) == 7.0, f"a negative sample is as loud as a positive one, got {rms([-7])!r}"
    assert rms([0] * 320) == 0.0, "a frame of zeros has rms 0.0"


def test_rms_of_an_empty_frame_is_zero():
    """An empty frame must give 0.0, not a ZeroDivisionError: real microphones send them."""
    got = rms([])
    assert got == 0.0, f"expected 0.0 for an empty frame, got {got!r}"


def test_a_quiet_room_is_silence():
    """Quiet frames outside a turn always return "silence"."""
    got = feed_all(Endpointer(), [QUIET] * 100)
    assert got == ["silence"] * 100, f"two seconds of a quiet room must be all 'silence', got {sorted(set(got))!r}"


def test_a_click_does_not_start_a_turn():
    """Fewer than min_speech_ms of loud frames in a row never starts a turn."""
    got = feed_all(Endpointer(), [QUIET] * 5 + [LOUD] * 5 + [QUIET] * 50)
    assert got == ["silence"] * 60, f"5 loud frames are 100 ms, a click; expected only 'silence', got {sorted(set(got))!r}"


def test_one_quiet_frame_resets_the_loud_count():
    """Loud frames must be in a row: 9 loud, 1 quiet, 9 loud is still not a turn."""
    got = feed_all(Endpointer(), [LOUD] * 9 + [QUIET] + [LOUD] * 9)
    assert got == ["silence"] * 19, f"neither run reaches 10 loud frames in a row, got {got!r}"


def test_turn_starts_on_the_tenth_loud_frame():
    """The frame that completes 200 ms of loud frames returns "speech", not the one after it."""
    got = feed_all(Endpointer(), [LOUD] * 12)
    want = ["silence"] * 9 + ["speech"] * 3
    assert got == want, f"expected 9 x 'silence' then 'speech' from the 10th frame, got {got!r}"


def test_a_breath_does_not_end_the_turn():
    """A pause shorter than hangover_ms stays "speech", and a loud frame resets the quiet count."""
    endpointer = Endpointer()
    feed_all(endpointer, [LOUD] * 10)
    got = feed_all(endpointer, [QUIET] * 29 + [LOUD] + [QUIET] * 29)
    assert got == ["speech"] * 59, f"29 quiet frames are 580 ms, under the 600 ms hangover, twice; got {sorted(set(got))!r}"


def test_end_of_turn_comes_exactly_once():
    """The 30th quiet frame in a row returns "end_of_turn"; the frames after it are "silence"."""
    endpointer = Endpointer()
    got = feed_all(endpointer, [LOUD] * 20 + [QUIET] * 80)
    assert got.count("end_of_turn") == 1, f"expected exactly one 'end_of_turn', got {got.count('end_of_turn')}"
    assert got.index("end_of_turn") == 49, f"it belongs on the 30th quiet frame (index 49), got index {got.index('end_of_turn')}"
    assert got[50:] == ["silence"] * 50, f"after the turn ends the room is 'silence' again, got {sorted(set(got[50:]))!r}"


def test_two_turns_in_a_row():
    """After one turn ends, the same endpointer finds the next one from a clean start."""
    endpointer = Endpointer()
    got = feed_all(endpointer, ([LOUD] * 15 + [QUIET] * 40) * 2)
    assert got.count("end_of_turn") == 2, f"two sentences with a long pause are two turns, got {got.count('end_of_turn')}"
    assert got[55:64] == ["silence"] * 9, f"the second turn also needs 10 loud frames to start, got {got[55:64]!r}"
    assert got[64] == "speech", f"the 10th loud frame of the second turn is 'speech', got {got[64]!r}"


def test_threshold_is_inclusive():
    """A frame whose rms equals the threshold counts as loud."""
    exactly = [500, -500] * 160
    just_under = [499, -499] * 160
    assert feed_all(Endpointer(), [exactly] * 10)[-1] == "speech", "rms 500.0 with threshold 500.0 is loud (at or above)"
    assert feed_all(Endpointer(), [just_under] * 10)[-1] == "silence", "rms 499.0 is below the threshold of 500.0"


def test_settings_change_the_frame_counts():
    """Other settings are honoured: 100 ms to start, 200 ms to end, a higher threshold."""
    endpointer = Endpointer(threshold=4000.0, min_speech_ms=100, hangover_ms=200)
    assert feed_all(endpointer, [LOUD] * 20) == ["silence"] * 20, "rms 3000 is under a threshold of 4000"
    shout = [6000, -6000] * 160
    got = feed_all(endpointer, [shout] * 5 + [QUIET] * 10 + [QUIET])
    want = ["silence"] * 4 + ["speech"] * 10 + ["end_of_turn", "silence"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_lab_step_runs_on_microphone_frames():
    """The lab adapter feeds your Endpointer, survives an empty frame, and lab_reset starts afresh."""
    lab_reset()
    assert lab_step({"t": 0.0, "samples": []}) == "silence", "an empty frame is silence"
    got = [lab_step({"t": n * 0.02, "samples": LOUD}) for n in range(10)]
    assert got[-1] == "speech", f"ten loud frames through lab_step start a turn, got {got!r}"
    lab_reset()
    assert lab_step({"t": 0.0, "samples": QUIET}) == "silence", "after lab_reset the old turn is forgotten"
