import json
import logging

from challenge import AskResponse, Pipeline, log_stats

QUESTION = "What is the mobile transfer limit?"


class Capture(logging.Handler):
    """Collects what is written to the ragdocs.requests logger, as the API's file handler would."""

    def __init__(self):
        super().__init__()
        self.lines: list[str] = []
        self.levels: list[str] = []

    def emit(self, record):
        self.lines.append(record.getMessage())
        self.levels.append(record.levelname)


class FakeClock:
    def __init__(self, *readings: float):
        self.readings = list(readings)
        self.reads = 0

    def __call__(self) -> float:
        self.reads += 1
        return self.readings[self.reads - 1]


def run_ask(readings, abstained=False, k=None):
    """Build a pipeline from fakes, call ask once, return (response, log lines, levels, events)."""
    clock = FakeClock(*readings)
    events: list[tuple] = []

    def fake_search(question, k):
        events.append(("search", question, k, clock.reads))
        return ["chunk-1", "chunk-2"]

    def fake_answer(question, chunks):
        events.append(("answer", question, list(chunks), clock.reads))
        return AskResponse(
            answer="I don't know based on the provided documents." if abstained else "The limit is 100000 rupees [1].",
            citations=[] if abstained else [{"chunk_id": "transfers#0"}],
            abstained=abstained, latency_ms=0, input_tokens=95, output_tokens=6 if abstained else 7,
        )

    pipeline = Pipeline(search=fake_search, answer=fake_answer, clock=clock)
    logger = logging.getLogger("ragdocs.requests")
    handler = Capture()
    old_level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        response = pipeline.ask(QUESTION) if k is None else pipeline.ask(QUESTION, k=k)
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)
    return response, handler.lines, handler.levels, events, clock


def test_latency_is_elapsed_milliseconds_as_an_int():
    """A clock reading 10.0 then 10.25 seconds gives latency_ms == 250, an int."""
    response, _, _, _, _ = run_ask([10.0, 10.25])
    assert response.latency_ms == 250, f"expected 250 ms for 0.25 s, got {response.latency_ms!r}. perf_counter counts seconds: multiply by 1000."
    assert type(response.latency_ms) is int, f"latency_ms must be an int (use round), got {type(response.latency_ms).__name__}"


def test_latency_is_rounded_not_truncated():
    """An elapsed time of 40.6 ms is reported as 41."""
    response, _, _, _, _ = run_ask([3.0, 3.0406])
    assert response.latency_ms == 41, f"expected 41 for 40.6 ms, got {response.latency_ms!r}"


def test_ask_returns_the_answer_steps_response():
    """ask passes the question and k to search, the chunks to answer, and returns that response."""
    response, _, _, events, _ = run_ask([0.0, 0.5], k=2)
    assert [e[0] for e in events] == ["search", "answer"], f"expected search then answer, got {[e[0] for e in events]!r}"
    assert events[0][1:3] == (QUESTION, 2), f"search should get (question, k), got {events[0][1:3]!r}"
    assert events[1][2] == ["chunk-1", "chunk-2"], f"answer should get the chunks search returned, got {events[1][2]!r}"
    assert response.answer == "The limit is 100000 rupees [1].", f"unexpected answer {response.answer!r}"
    _, _, _, events, _ = run_ask([0.0, 0.5])
    assert events[0][2] == 5, f"k defaults to 5, got {events[0][2]!r}"


def test_the_timer_covers_search_and_answer():
    """The clock is read exactly twice: once before the search and once after the answer."""
    _, _, _, events, clock = run_ask([1.0, 2.0])
    assert events[0][3] == 1, f"the clock must be read once before search runs; it had been read {events[0][3]} time(s)"
    assert events[1][3] == 1, f"the clock must not be read between search and answer; reads so far: {events[1][3]}"
    assert clock.reads == 2, f"expected exactly 2 clock reads, got {clock.reads}"


def test_one_json_line_is_logged_at_info():
    """ask writes one INFO record whose message is the JSON line from the lesson."""
    _, lines, levels, _, _ = run_ask([10.0, 10.25])
    assert len(lines) == 1, f"expected exactly one log record on 'ragdocs.requests', got {len(lines)}. Use log.info(...)."
    assert levels == ["INFO"], f"expected level INFO, got {levels!r}"
    record = json.loads(lines[0])
    want = {"event": "ask", "question": QUESTION, "abstained": False, "latency_ms": 250, "input_tokens": 95, "output_tokens": 7}
    assert record == want, f"expected {want!r}, got {record!r}"


def test_answer_and_citations_stay_out_of_the_log():
    """The log record has the numbers but not the answer text or the citations."""
    _, lines, _, _, _ = run_ask([0.0, 0.001], abstained=True)
    record = json.loads(lines[0])
    assert "answer" not in record and "citations" not in record, f"answer and citations must be excluded, got keys {list(record)!r}"
    assert record["abstained"] is True and record["latency_ms"] == 1, f"got {record!r}"


def test_log_stats_summarises_the_file():
    """log_stats counts requests and computes abstain rate, median latency and mean tokens."""
    def line(abstained, latency_ms, input_tokens, output_tokens):
        return json.dumps({"event": "ask", "question": "q", "abstained": abstained, "latency_ms": latency_ms,
                           "input_tokens": input_tokens, "output_tokens": output_tokens})

    lines = [line(False, 200, 100, 8), line(True, 900, 80, 6), "", line(False, 230, 95, 7), line(False, 120, 85, 5), "  \n"]
    got = log_stats(lines)
    want = {"requests": 4, "abstain_rate": 0.25, "median_latency_ms": 215.0, "mean_input_tokens": 90.0, "mean_output_tokens": 6.5}
    assert set(got) == set(want), f"expected keys {sorted(want)!r}, got {sorted(got)!r}"
    for key, value in want.items():
        assert abs(got[key] - value) < 1e-9, f"{key}: expected {value}, got {got[key]!r}"


def test_log_stats_on_a_single_record():
    """One abstained record gives abstain_rate 1.0 and its own numbers as median and means."""
    got = log_stats(['{"event": "ask", "question": "q", "abstained": true, "latency_ms": 12, "input_tokens": 95, "output_tokens": 6}\n'])
    want = {"requests": 1, "abstain_rate": 1.0, "median_latency_ms": 12, "mean_input_tokens": 95, "mean_output_tokens": 6}
    for key, value in want.items():
        assert abs(got[key] - value) < 1e-9, f"{key}: expected {value}, got {got[key]!r}"
