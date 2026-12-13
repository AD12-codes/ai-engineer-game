# Lesson 12, challenge 2: time every request, log it, and read the log back.
import json
import logging
import statistics
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass

log = logging.getLogger("ragdocs.requests")


@dataclass(kw_only=True)
class AskResponse:
    answer: str
    citations: list
    abstained: bool
    latency_ms: int
    input_tokens: int
    output_tokens: int


@dataclass
class Pipeline:
    search: Callable[[str, int], list]
    answer: Callable[[str, list], AskResponse]
    clock: Callable[[], float] = time.perf_counter

    def ask(self, question: str, k: int = 5) -> AskResponse:
        """Time the whole request, log one JSON line, return the response."""
        raise NotImplementedError("clock, search + answer, clock again, set latency_ms, log.info(json.dumps(...))")


def log_stats(lines: list[str]) -> dict:
    """Summarise lines of logs/requests.jsonl."""
    raise NotImplementedError("json.loads each non-blank line, then statistics.median and statistics.mean")
