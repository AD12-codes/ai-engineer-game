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
        started = self.clock()
        response = self.answer(question, self.search(question, k))
        response.latency_ms = round((self.clock() - started) * 1000)
        numbers = {key: value for key, value in asdict(response).items() if key not in {"answer", "citations"}}
        log.info(json.dumps({"event": "ask", "question": question, **numbers}))
        return response


def log_stats(lines: list[str]) -> dict:
    """Summarise lines of logs/requests.jsonl."""
    records = [json.loads(line) for line in lines if line.strip()]
    return {
        "requests": len(records),
        "abstain_rate": sum(1 for record in records if record["abstained"]) / len(records),
        "median_latency_ms": statistics.median(record["latency_ms"] for record in records),
        "mean_input_tokens": statistics.mean(record["input_tokens"] for record in records),
        "mean_output_tokens": statistics.mean(record["output_tokens"] for record in records),
    }
