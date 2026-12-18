from challenge import split_sentences, voice_turn

ANSWER = "Six tasks are open. The next one is due on Wednesday."
KEYS = ["agent_ms", "answer", "first_audio_ms", "stt_ms", "total_ms", "transcript", "tts_first_ms"]


class Fakes:
    """A clock that only moves when a fake says so, and three fakes that record what they were given.

    Every step is a multiple of 1/8 second, so the float sums are exact.
    """

    def __init__(self, heard="how many tasks are open", answer=ANSWER, chunks_per_sentence=2):
        self.now = 100.0
        self.heard, self.answer, self.chunks_per_sentence = heard, answer, chunks_per_sentence
        self.tasks, self.spoken, self.audio = [], [], []

    def clock(self):
        return self.now

    def transcribe(self, pcm):
        self.now += 0.25
        return self.heard

    def run(self, task):
        self.tasks.append(task)
        self.now += 1.25
        return self.answer

    def speak(self, sentence):
        self.spoken.append(sentence)
        for n in range(self.chunks_per_sentence):
            self.now += 0.25 if n == 0 else 0.5
            yield f"{sentence}#{n}".encode()

    def on_audio(self, chunk):
        self.audio.append((self.now, chunk))

    def turn(self):
        return voice_turn(b"\x00\x00" * 16000, self.transcribe, self.run, self.speak, self.clock, self.on_audio)


def test_split_after_sentence_marks():
    """A full stop, exclamation mark or question mark followed by whitespace ends a sentence."""
    got = split_sentences("Six tasks are open. The next is due Wednesday!  Shall I read them?")
    want = ["Six tasks are open.", "The next is due Wednesday!", "Shall I read them?"]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_split_keeps_decimals_and_drops_empties():
    """A dot inside a number is not a sentence end, and blank input gives no sentences."""
    got = split_sentences("You studied 3.5 hours.")
    assert got == ["You studied 3.5 hours."], f"'3.5' has no whitespace after the dot, so it stays whole; got {got!r}"
    assert split_sentences("   ") == [], f"blank text has no sentences, got {split_sentences('   ')!r}"
    got = split_sentences("  One.\nTwo  ")
    assert got == ["One.", "Two"], f"a newline is whitespace, pieces are stripped, the last needs no full stop; got {got!r}"


def test_timings_of_a_normal_turn():
    """Each part is timed with the clock that was passed in, in whole milliseconds."""
    fakes = Fakes()
    got = fakes.turn()
    assert sorted(got) == KEYS, f"the result has exactly these keys {KEYS!r}, got {sorted(got)!r}"
    assert got["transcript"] == "how many tasks are open" and got["answer"] == ANSWER, f"got {got!r}"
    assert got["stt_ms"] == 250, f"transcribing took 0.25 s on the fake clock, got stt_ms {got['stt_ms']!r}"
    assert got["agent_ms"] == 1250, f"the agent took 1.25 s, got agent_ms {got['agent_ms']!r}"
    assert got["tts_first_ms"] == 250, f"the first chunk came 0.25 s after the answer, got {got['tts_first_ms']!r}"
    assert got["first_audio_ms"] == 1750, f"250 + 1250 + 250 = 1750, got {got['first_audio_ms']!r}"
    assert got["total_ms"] == 3000, f"two sentences of 0.75 s each end 3.0 s into the turn, got {got['total_ms']!r}"
    assert all(isinstance(got[key], int) for key in KEYS if key.endswith("_ms")), "times are whole numbers (use round)"


def test_answer_is_spoken_sentence_by_sentence():
    """speak is called once per sentence, in order, and the agent gets the transcript."""
    fakes = Fakes()
    fakes.turn()
    assert fakes.tasks == ["how many tasks are open"], f"run must be called once with the transcript, got {fakes.tasks!r}"
    want = ["Six tasks are open.", "The next one is due on Wednesday."]
    assert fakes.spoken == want, f"expected one speak call per sentence {want!r}, got {fakes.spoken!r}"


def test_chunks_are_passed_on_as_they_arrive():
    """Every chunk goes to on_audio in order, at the moment it is produced, not after the turn."""
    fakes = Fakes()
    fakes.turn()
    times = [t - 100.0 for t, chunk in fakes.audio]
    assert times == [1.75, 2.25, 2.5, 3.0], f"each chunk must reach on_audio as soon as speak yields it; arrival times were {times!r}"
    chunks = [chunk for t, chunk in fakes.audio]
    want = [b"Six tasks are open.#0", b"Six tasks are open.#1",
            b"The next one is due on Wednesday.#0", b"The next one is due on Wednesday.#1"]
    assert chunks == want, f"expected the chunks in order {want!r}, got {chunks!r}"


def test_first_audio_does_not_wait_for_a_long_answer():
    """Splitting pays off: a five-sentence answer has the same time to first audio as a short one."""
    long_answer = "One. Two. Three. Four. Five."
    got = Fakes(answer=long_answer).turn()
    assert got["first_audio_ms"] == 1750, f"the first sentence is spoken at once, expected 1750, got {got['first_audio_ms']!r}"
    assert got["total_ms"] == 250 + 1250 + 5 * 750, f"five sentences of 0.75 s each, got total_ms {got['total_ms']!r}"


def test_empty_transcript_skips_the_agent():
    """Nothing was said: no model call, no speech, and only the transcription is timed."""
    fakes = Fakes(heard="  \n")
    got = fakes.turn()
    assert fakes.tasks == [], f"run must not be called for an empty transcript, it was called with {fakes.tasks!r}"
    assert fakes.spoken == [] and fakes.audio == [], "nothing may be spoken for an empty transcript"
    want = {"transcript": "", "answer": "", "stt_ms": 250, "agent_ms": 0, "tts_first_ms": 0,
            "first_audio_ms": 250, "total_ms": 250}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_answer_with_no_audio():
    """If speak yields nothing, tts_first_ms is 0 and the turn still ends cleanly."""
    fakes = Fakes(chunks_per_sentence=0)
    got = fakes.turn()
    assert got["tts_first_ms"] == 0, f"no chunk arrived, so tts_first_ms is 0, got {got['tts_first_ms']!r}"
    assert got["first_audio_ms"] == 1500 and got["total_ms"] == 1500, f"got {got!r}"
    assert fakes.spoken == ["Six tasks are open.", "The next one is due on Wednesday."], "speak is still called per sentence"


def test_transcript_is_stripped():
    """Whitespace around the transcript is removed before the agent sees it."""
    fakes = Fakes(heard="  how many tasks are open \n")
    got = fakes.turn()
    assert fakes.tasks == ["how many tasks are open"], f"run must get the stripped transcript, got {fakes.tasks!r}"
    assert got["transcript"] == "how many tasks are open", f"got {got['transcript']!r}"
