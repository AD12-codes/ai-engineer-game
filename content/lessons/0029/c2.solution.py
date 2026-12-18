"""Lesson 29, challenge 2: one spoken turn, sentence by sentence, with the time to first audio. Reference solution."""
import re
from collections.abc import Callable, Iterable

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    """Split after . ! or ? when whitespace follows. "3.5 hours" stays whole. No empty pieces."""
    return [part.strip() for part in _SENTENCE_END.split(text.strip()) if part.strip()]


def voice_turn(
    pcm: bytes,
    transcribe: Callable[[bytes], str],
    run: Callable[[str], str],
    speak: Callable[[str], Iterable[bytes]],
    clock: Callable[[], float],
    on_audio: Callable[[bytes], None] = lambda chunk: None,
) -> dict:
    """Run one turn and time it. Returns transcript, answer and five times in whole milliseconds."""
    def ms(start: float, end: float) -> int:
        return round((end - start) * 1000)

    started = clock()
    transcript = transcribe(pcm).strip()
    after_stt = clock()
    stt_ms = ms(started, after_stt)
    if not transcript:  # a cough or a door: do not pay a model to answer it
        return {"transcript": "", "answer": "", "stt_ms": stt_ms, "agent_ms": 0, "tts_first_ms": 0,
                "first_audio_ms": stt_ms, "total_ms": stt_ms}

    answer = run(transcript)
    after_agent = clock()

    first_audio = None
    for sentence in split_sentences(answer):
        for chunk in speak(sentence):
            if first_audio is None:
                first_audio = clock()
            on_audio(chunk)

    agent_ms = ms(after_stt, after_agent)
    tts_first_ms = ms(after_agent, first_audio) if first_audio is not None else 0
    return {"transcript": transcript, "answer": answer, "stt_ms": stt_ms, "agent_ms": agent_ms,
            "tts_first_ms": tts_first_ms, "first_audio_ms": stt_ms + agent_ms + tts_first_ms,
            "total_ms": ms(started, clock())}
