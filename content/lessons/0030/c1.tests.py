from challenge import Tracer, observe, token_totals


class FakeClock:
    """Time that only moves when a test says so. Values are milliseconds."""

    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now

    def advance(self, ms):
        self.now += ms


def shape(tracer):
    return [(s["id"], s["parent"], s["name"], s["type"]) for s in tracer.spans]


def test_start_opens_a_root_span():
    """The first span has id 1, no parent, the clock's time as start, and is still open."""
    clock = FakeClock()
    clock.advance(5)
    tracer = Tracer(clock)
    span = tracer.start("opsagent", as_type="agent")
    want = {"id": 1, "parent": None, "name": "opsagent", "type": "agent",
            "start": 5, "end": None, "duration": None, "usage": None, "error": None}
    assert span == want, f"expected {want!r}, got {span!r}"
    assert tracer.spans == [want], f"the span must be appended to tracer.spans, which is {tracer.spans!r}"
    assert tracer.current() is span, "the new span must be pushed on the stack so that it is the current one"
    plain = Tracer(FakeClock()).start("step")
    assert plain["type"] == "span", f"as_type defaults to 'span', got {plain['type']!r}"


def test_end_records_duration_and_closes():
    """end sets end and duration from the clock and pops the span off the stack."""
    clock = FakeClock()
    tracer = Tracer(clock)
    span = tracer.start("sql_query", as_type="tool")
    clock.advance(40)
    tracer.end(span)
    assert (span["end"], span["duration"], span["error"]) == (40, 40, None), \
        f"expected end 40, duration 40, error None, got {(span['end'], span['duration'], span['error'])!r}"
    assert tracer.current() is None, "after end the span must be popped: no span should be open"


def test_children_and_siblings():
    """A span started inside another is its child, and the next one after it ends is a sibling."""
    tracer = Tracer(FakeClock())
    root = tracer.start("opsagent", "agent")
    first = tracer.start("call_model", "generation")
    tracer.end(first)
    second = tracer.start("sql_query", "tool")
    inner = tracer.start("db", "span")
    tracer.end(inner)
    tracer.end(second)
    tracer.end(root)
    want = [(1, None, "opsagent", "agent"), (2, 1, "call_model", "generation"), (3, 1, "sql_query", "tool"), (4, 3, "db", "span")]
    assert shape(tracer) == want, f"expected (id, parent, name, type) {want!r}, got {shape(tracer)!r}"


def test_observe_wraps_a_function():
    """The decorated function gets its arguments, returns its value, and leaves one timed span."""
    clock = FakeClock()
    tracer = Tracer(clock)

    @observe(tracer, "sql_query", as_type="tool")
    def sql_query(sql, limit=50):
        clock.advance(12)
        return f"{sql} / {limit}"

    got = sql_query("SELECT 1", limit=5)
    assert got == "SELECT 1 / 5", f"the wrapper must pass arguments through and return the result, got {got!r}"
    assert shape(tracer) == [(1, None, "sql_query", "tool")], f"expected one tool span, got {shape(tracer)!r}"
    assert tracer.spans[0]["duration"] == 12, f"the span should last the 12 ms the function took, got {tracer.spans[0]['duration']!r}"
    assert tracer.current() is None, "the span must be closed when the function returns"


def test_observe_explicit_form_leaves_the_original_alone():
    """observe(...)(fn) returns a new traced function, and calling the original records nothing."""
    tracer = Tracer(FakeClock())

    def shout(text):
        return text.upper()

    traced = observe(tracer, "shout", as_type="tool")(shout)
    assert shout("quiet") == "QUIET" and tracer.spans == [], "calling the original function must not create a span"
    assert traced("it works") == "IT WORKS", "the traced function must return what the original returns"
    assert traced("again") == "AGAIN"
    assert shape(tracer) == [(1, None, "shout", "tool"), (2, None, "shout", "tool")], \
        f"each call of the traced function is one new root span, got {shape(tracer)!r}"


def test_exception_closes_the_span_and_carries_on():
    """When the function raises, the span ends with the error text and the same exception reaches the caller."""
    clock = FakeClock()
    tracer = Tracer(clock)
    boom = ValueError("only SELECT statements are allowed")

    @observe(tracer, "sql_query", as_type="tool")
    def sql_query(sql):
        clock.advance(3)
        raise boom

    try:
        sql_query("DELETE FROM tickets")
    except ValueError as exc:
        assert exc is boom, "re-raise the original exception, not a new one"
    else:
        raise AssertionError("the exception was swallowed: the caller must still see it")
    span = tracer.spans[0]
    assert span["error"] == "ValueError: only SELECT statements are allowed", f"wrong error text: {span['error']!r}"
    assert (span["end"], span["duration"]) == (3, 3), f"a failed span is still timed, got end {span['end']!r}, duration {span['duration']!r}"
    assert tracer.current() is None, "a failed span must still be popped, or every later span becomes its child"


def test_an_agent_run_becomes_a_tree():
    """A traced run gives the lesson's four spans: an agent root, two generations and one tool."""
    clock = FakeClock()
    tracer = Tracer(clock)

    @observe(tracer, "call_model", as_type="generation")
    def call_model(messages):
        clock.advance(300)
        tracer.update_current(usage={"input": 100, "output": 20})
        return "reply"

    @observe(tracer, "sql_query", as_type="tool")
    def sql_query(sql):
        clock.advance(40)
        return "[[3]]"

    @observe(tracer, "opsagent", as_type="agent")
    def run_agent(task):
        clock.advance(1)
        call_model([task])
        sql_query("SELECT COUNT(*) FROM tickets")
        call_model([task, "result"])
        return "3 tickets are open."

    clock.advance(1000)
    assert run_agent("How many tickets are open?") == "3 tickets are open."
    want = [(1, None, "opsagent", "agent"), (2, 1, "call_model", "generation"),
            (3, 1, "sql_query", "tool"), (4, 1, "call_model", "generation")]
    assert shape(tracer) == want, f"expected the tree {want!r}, got {shape(tracer)!r}"
    durations = [s["duration"] for s in tracer.spans]
    assert durations == [641, 300, 40, 300], f"expected durations [641, 300, 40, 300] ms, got {durations!r}"
    assert tracer.spans[0]["start"] == 1000 and tracer.spans[2]["start"] == 1301, \
        f"start times come from the clock: expected 1000 and 1301, got {tracer.spans[0]['start']!r} and {tracer.spans[2]['start']!r}"
    assert tracer.spans[1]["usage"] == {"input": 100, "output": 20} and tracer.spans[0]["usage"] is None, \
        "usage belongs on the generation spans only"
    totals = token_totals(tracer.spans)
    assert totals == {"input": 200, "output": 40}, f"two model calls should total 200 in and 40 out, got {totals!r}"


def test_token_totals_skips_spans_without_usage():
    """token_totals adds only spans that have usage, and is zero when none has."""
    spans = [{"usage": None}, {"usage": {"input": 120, "output": 30}}, {"usage": None}, {"usage": {"input": 80, "output": 5}}]
    got = token_totals(spans)
    assert got == {"input": 200, "output": 35}, f"expected {{'input': 200, 'output': 35}}, got {got!r}"
    assert token_totals([{"usage": None}]) == {"input": 0, "output": 0}, "no usage anywhere should total zero"
    assert token_totals([]) == {"input": 0, "output": 0}, "an empty trace should total zero"
