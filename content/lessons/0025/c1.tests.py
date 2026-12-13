import copy

from challenge import REFUSED, Tool, ToolRegistry, run_agent

SCHEMA = {"type": "object", "properties": {}}


def reply(*blocks):
    """A fake model response: 100 input tokens and 20 output tokens per call."""
    return {"output": {"message": {"role": "assistant", "content": list(blocks)}},
            "usage": {"inputTokens": 100, "outputTokens": 20}}


def use(name, use_id="u1", **args):
    return {"toolUse": {"toolUseId": use_id, "name": name, "input": args}}


class Scripted:
    """Replays fixed turns and remembers what it was shown on each call."""

    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []
        self.specs = []

    def __call__(self, messages, specs):
        self.seen.append(copy.deepcopy(messages))
        self.specs.append(specs)
        if not self.turns:
            raise AssertionError("the model was called more often than the script allows")
        return self.turns.pop(0)


def registry(log):
    def sql_query(sql):
        log.append(("sql_query", sql))
        return "[[3]]"

    def add_ticket_note(ticket_id, note):
        log.append(("add_ticket_note", ticket_id, note))
        return f"note saved on ticket {ticket_id}"

    r = ToolRegistry()
    r.register(Tool("sql_query", "Run a SELECT.", SCHEMA, sql_query))
    r.register(Tool("add_ticket_note", "Save a note. This changes the database.", SCHEMA, add_ticket_note, risky=True))
    return r


def test_plain_text_ends_the_run():
    """A reply with no toolUse block stops with end_turn and the text as the answer."""
    model = Scripted([reply({"text": "There are "}, {"text": "3 open tickets."})])
    got = run_agent("How many?", registry([]), model=model)
    assert isinstance(got, dict), f"run_agent must return a dict, got {type(got).__name__}"
    assert got["stopped_reason"] == "end_turn", f"expected stopped_reason 'end_turn', got {got['stopped_reason']!r}"
    assert got["answer"] == "There are 3 open tickets.", f"the answer is the text blocks joined, got {got['answer']!r}"
    assert got["steps"] == [] and got["sources"] == [] and got["confidence"] is None, \
        f"end_turn has no steps, no sources and confidence None, got {got!r}"
    assert (got["input_tokens"], got["output_tokens"]) == (100, 20), \
        f"one model call is 100 in and 20 out, got {got['input_tokens']} and {got['output_tokens']}"


def test_tool_then_final_answer():
    """A tool call followed by a valid final_answer stops with final_answer and its fields."""
    log = []
    model = Scripted([
        reply(use("sql_query", sql="SELECT COUNT(*) FROM tickets")),
        reply(use("final_answer", answer="3 tickets are open.", sources=["tickets table"], confidence="high")),
    ])
    got = run_agent("How many tickets are open?", registry(log), model=model)
    assert got["stopped_reason"] == "final_answer", f"expected 'final_answer', got {got['stopped_reason']!r}"
    assert got["answer"] == "3 tickets are open.", f"wrong answer: {got['answer']!r}"
    assert got["sources"] == ["tickets table"] and got["confidence"] == "high", \
        f"sources and confidence come from the validated final answer, got {got['sources']!r} and {got['confidence']!r}"
    want_step = {"tool": "sql_query", "args": {"sql": "SELECT COUNT(*) FROM tickets"}, "result": "[[3]]", "ok": True}
    assert got["steps"] == [want_step], f"expected one step {want_step!r}, got {got['steps']!r}"
    assert (got["input_tokens"], got["output_tokens"]) == (200, 40), \
        f"two model calls are 200 in and 40 out, got {got['input_tokens']} and {got['output_tokens']}"
    assert log == [("sql_query", "SELECT COUNT(*) FROM tickets")], f"the tool should run exactly once, log is {log!r}"


def test_model_is_offered_final_answer_and_sees_the_task():
    """The first call gets the task as a user message and specs that end with final_answer."""
    model = Scripted([reply({"text": "ok"})])
    run_agent("Count the orders.", registry([]), model=model)
    assert model.seen[0] == [{"role": "user", "content": [{"text": "Count the orders."}]}], \
        f"the first message must be the task as a user message, the model saw {model.seen[0]!r}"
    names = [spec["toolSpec"]["name"] for spec in model.specs[0]]
    assert names == ["sql_query", "add_ticket_note", "final_answer"], \
        f"specs must be tools.specs() + [FINAL_ANSWER_SPEC], the model was offered {names!r}"


def test_step_limit_stops_a_stubborn_model():
    """A model that never stops is cut off after max_steps calls with reason max_steps."""
    calls = []

    def stubborn(messages, specs):
        calls.append(1)
        return reply(use("sql_query", sql="SELECT 1"))

    got = run_agent("Count the orders.", registry([]), max_steps=3, model=stubborn)
    assert len(calls) == 3, f"max_steps=3 allows exactly 3 model calls, you made {len(calls)}"
    assert got["stopped_reason"] == "max_steps", f"expected 'max_steps', got {got['stopped_reason']!r}"
    assert got["answer"] == "", f"a run that hit the limit has an empty answer, got {got['answer']!r}"
    assert len(got["steps"]) == 3 and got["input_tokens"] == 300, \
        f"expected 3 steps and 300 input tokens, got {len(got['steps'])} steps and {got['input_tokens']} tokens"


def test_risky_tool_is_refused_by_default():
    """Without a confirm argument a risky tool does not run and the model is told so."""
    log = []
    model = Scripted([
        reply(use("add_ticket_note", use_id="n1", ticket_id=2, note="escalated")),
        reply({"text": "I could not save the note."}),
    ])
    got = run_agent("Leave a note.", registry(log), model=model)
    assert log == [], f"the risky tool ran without approval: {log!r}"
    assert got["steps"] == [{"tool": "add_ticket_note", "args": {"ticket_id": 2, "note": "escalated"},
                             "result": REFUSED, "ok": False}], f"the refusal must be recorded as a failed step, got {got['steps']!r}"
    back = model.seen[1][-1]
    assert back["role"] == "user", f"tool results go back in a user message, got role {back['role']!r}"
    assert back["content"] == [{"toolResult": {"toolUseId": "n1", "content": [{"text": REFUSED}], "status": "error"}}], \
        f"the model must receive the refusal as an error tool result, it got {back['content']!r}"


def test_confirm_is_asked_only_for_risky_tools():
    """confirm receives (name, args) for the risky tool only, and a yes lets it run."""
    log, asked = [], []

    def yes(name, args):
        asked.append((name, args))
        return True

    model = Scripted([
        reply(use("sql_query", sql="SELECT 1")),
        reply(use("add_ticket_note", ticket_id=2, note="escalated")),
        reply(use("final_answer", answer="Saved.", confidence="medium")),
    ])
    got = run_agent("Leave a note.", registry(log), model=model, confirm=yes)
    assert asked == [("add_ticket_note", {"ticket_id": 2, "note": "escalated"})], \
        f"confirm should be asked once, for the risky tool, with (name, args). It was asked {asked!r}"
    assert ("add_ticket_note", 2, "escalated") in log, f"confirm said yes, so the tool must run. Log: {log!r}"
    assert got["steps"][1]["result"] == "note saved on ticket 2" and got["steps"][1]["ok"] is True, \
        f"the confirmed step should hold the tool's own result, got {got['steps'][1]!r}"
    assert got["sources"] == [], f"a final answer without sources gets [], got {got['sources']!r}"


def test_bad_final_answer_goes_back_to_the_model():
    """A final_answer that fails validation is returned as an error and costs a step."""
    model = Scripted([
        reply(use("final_answer", use_id="f1", answer="Done.", confidence="certain")),
        reply(use("final_answer", use_id="f2", answer="Done.", confidence="high")),
    ])
    got = run_agent("Do it.", registry([]), model=model)
    assert got["stopped_reason"] == "final_answer" and got["confidence"] == "high", \
        f"the second, valid final_answer should end the run, got {got['stopped_reason']!r} / {got['confidence']!r}"
    assert len(got["steps"]) == 1 and got["steps"][0]["tool"] == "final_answer" and got["steps"][0]["ok"] is False, \
        f"the failed final_answer is a step with ok False, got {got['steps']!r}"
    want = "error: final_answer did not match the schema: confidence: must be 'high', 'medium' or 'low'"
    assert got["steps"][0]["result"] == want, f"expected the result {want!r}, got {got['steps'][0]['result']!r}"
    sent = model.seen[1][-1]["content"][0]["toolResult"]
    assert sent["toolUseId"] == "f1" and sent["status"] == "error", f"the error must go back against toolUseId f1, got {sent!r}"
    assert got["input_tokens"] == 200, f"the retry is a second model call (200 tokens), got {got['input_tokens']}"


def test_two_requests_in_one_message_share_one_reply():
    """Two toolUse blocks in one model message give two steps and one user message with two results."""
    model = Scripted([
        reply({"text": "Checking both."}, use("sql_query", use_id="a", sql="SELECT 1"), use("nope", use_id="b")),
        reply({"text": "Done."}),
    ])
    got = run_agent("Check.", registry([]), model=model)
    assert [s["tool"] for s in got["steps"]] == ["sql_query", "nope"], f"expected two steps in order, got {got['steps']!r}"
    assert got["steps"][1]["ok"] is False, "an unknown tool is a failed step (tools.call reports it), not an exception"
    seen = model.seen[1]
    assert len(seen) == 3, f"after one round the conversation is task, assistant, results (3 messages), the model saw {len(seen)}"
    ids = [block["toolResult"]["toolUseId"] for block in seen[2]["content"]]
    statuses = [block["toolResult"]["status"] for block in seen[2]["content"]]
    assert ids == ["a", "b"] and statuses == ["success", "error"], \
        f"expected results for a (success) and b (error) in one message, got {ids!r} {statuses!r}"
