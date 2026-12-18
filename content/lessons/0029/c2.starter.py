"""Lesson 29, challenge 2: one spoken turn, sentence by sentence, with the time to first audio.

Replace each NotImplementedError with your code. Keep the names and signatures.
"""
import re
from collections.abc import Callable, Iterable


def split_sentences(text: str) -> list[str]:
    """Split after . ! or ? when whitespace follows. "3.5 hours" stays whole. No empty pieces."""
    raise NotImplementedError("split on whitespace that follows . ! or ?, strip, drop empties")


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

    raise NotImplementedError("transcribe, run, speak each sentence; read the clock between the parts")
