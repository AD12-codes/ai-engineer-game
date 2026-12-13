import copy

from challenge import (END, REFUSED, Tool, ToolRegistry, after_model, after_tools, initial_state,
                       model_node, result_from_state, tools_node)

SPECS = [{"toolSpec": {"name": "sql_query"}}, {"toolSpec": {"name": "final_answer"}}]
APPENDED = ("messages", "steps")  # the keys with the operator.add reducer


def reply(*blocks):
    return {"output": {"message": {"role": "assistant", "content": list(blocks)}},
            "usage": {"inputTokens": 100, "outputTokens": 20}}


def use(name, use_id="u1", **args):
    return {"toolUse": {"toolUseId": use_id, "name": name, "input": args}}


class Scripted:
    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []

    def __call__(self, messages, specs):
        self.seen.append(copy.deepcopy(messages))
        return self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]


def registry(log):
    def sql_query(sql):
        log.append(("sql_query", sql))
        return "[[3]]"

    def add_ticket_note(ticket_id, note):
        log.append(("add_ticket_note", ticket_id, note))
        return f"note saved on ticket {ticket_id}"

    r = ToolRegistry()
    r.register(Tool("sql_query", sql_query))
    r.register(Tool("add_ticket_note", add_ticket_note, risky=True))
    return r


def merge(state, patch):
    out = dict(state)
    for key, value in patch.items():
        out[key] = state[key] + value if key in APPENDED else value
    return out


def run_graph(task, tools, model, max_steps=8, confirm=None):
    """The lesson's graph: START -> model, model -> tools or END, tools -> model or END."""
    state, node, order = initial_state(task), "model", []
    for _ in range(2 * max_steps + 5):  # the recursion limit: a backstop above anything max_steps allows
        order.append(node)
        if node == "model":
            state = merge(state, model_node(state, model, SPECS))
            node = after_model(state)
        else:
            patch = tools_node(state, tools, confirm) if confirm else tools_node(state, tools)
            state = merge(state, patch)
            node = after_tools(state, max_steps)
        if node == END:
            return result_from_state(state), order
    raise AssertionError(f"the graph never reached END; nodes ran in this order: {order}")


def test_model_node_returns_a_patch():
    """model_node returns the new message, turns + 1 and the token totals, and nothing else."""
    state = initial_state("How many tickets are open?")
    state.update(turns=2, input_tokens=200, output_tokens=40)
    before = copy.deepcopy(state)
    model = Scripted([reply(use("sql_query", sql="SELECT 1"))])
    patch = model_node(state, model, SPECS)
    want = {"messages": [{"role": "assistant", "content": [use("sql_query", sql="SELECT 1")]}],
            "turns": 3, "input_tokens": 300, "output_tokens": 60}
    assert patch == want, f"expected the patch {want!r}, got {patch!r}"
    assert state == before, "model_node must not change the state it was given: return a patch"
    assert model.seen == [before["messages"]], "the model must be called once with state['messages']"


def test_after_model_routes_on_tool_use():
    """after_model is 'tools' when the last message has a toolUse block and END when it has none."""
    asks = {"messages": [{"role": "assistant", "content": [{"text": "Let me check."}, use("sql_query", sql="SELECT 1")]}]}
    assert after_model(asks) == "tools", f"a toolUse block after a text block still means 'tools', got {after_model(asks)!r}"
    plain = {"messages": [{"role": "assistant", "content": [use("sql_query")]},
                          {"role": "assistant", "content": [{"text": "3 tickets are open."}]}]}
    assert after_model(plain) == END, f"only the LAST message counts: plain text means END, got {after_model(plain)!r}"


def test_after_tools_routes_on_final_and_turns():
    """after_tools is END with a final answer or at the step limit, otherwise 'model'."""
    assert after_tools({"final": None, "turns": 3}, 8) == "model", "no final answer and 3 of 8 turns used: go back to 'model'"
    assert after_tools({"final": {"answer": "x"}, "turns": 1}, 8) == END, "a final answer ends the run"
    assert after_tools({"final": None, "turns": 8}, 8) == END, "turns == max_steps means the limit is reached: END"
    assert after_tools({"final": None, "turns": 7}, 8) == "model", "7 of 8 turns used leaves one more model call"


def test_result_names_the_three_stop_reasons():
    """result_from_state reports final_answer, end_turn or max_steps from the shape of the final state."""
    base = {"steps": [], "turns": 1, "input_tokens": 100, "output_tokens": 20}
    final = result_from_state({**base, "final": {"answer": "3 open.", "sources": ["shop.db"], "confidence": "high"},
                               "messages": [{"role": "assistant", "content": [use("final_answer")]}]})
    assert (final["stopped_reason"], final["answer"], final["sources"], final["confidence"]) == \
        ("final_answer", "3 open.", ["shop.db"], "high"), f"with final set, got {final!r}"
    text = result_from_state({**base, "final": None,
                              "messages": [{"role": "assistant", "content": [{"text": "It is "}, {"text": "3."}]}]})
    assert (text["stopped_reason"], text["answer"], text["sources"], text["confidence"]) == ("end_turn", "It is 3.", [], None), \
        f"a last message from the assistant means end_turn with its text joined, got {text!r}"
    cut = result_from_state({**base, "final": None,
                             "messages": [{"role": "user", "content": [{"toolResult": {"toolUseId": "u1"}}]}]})
    assert (cut["stopped_reason"], cut["answer"], cut["sources"], cut["confidence"]) == ("max_steps", "", [], None), \
        f"a last message of tool results means the limit cut the run short, got {cut!r}"
    assert sorted(cut) == ["answer", "confidence", "input_tokens", "output_tokens", "sources", "steps", "stopped_reason"], \
        f"the result needs exactly the seven keys of run_agent's result, got {sorted(cut)!r}"


def test_graph_tool_then_final_answer():
    """On the graph, a tool call then final_answer runs model, tools, model, tools and ends with final_answer."""
    log = []
    model = Scripted([reply(use("sql_query", sql="SELECT COUNT(*) FROM tickets")),
                      reply(use("final_answer", answer="3 tickets are open.", sources=["tickets table"], confidence="high"))])
    got, order = run_graph("How many tickets are open?", registry(log), model)
    assert order == ["model", "tools", "model", "tools"], f"expected model, tools, model, tools, got {order!r}"
    assert got["stopped_reason"] == "final_answer" and got["answer"] == "3 tickets are open.", f"got {got!r}"
    assert got["steps"] == [{"tool": "sql_query", "args": {"sql": "SELECT COUNT(*) FROM tickets"}, "result": "[[3]]", "ok": True}], \
        f"expected the one sql_query step, got {got['steps']!r}"
    assert (got["input_tokens"], got["output_tokens"]) == (200, 40), \
        f"two model calls are 200 in and 40 out, got {got['input_tokens']} and {got['output_tokens']}"
    assert len(model.seen[1]) == 3, f"on its second call the model must see task, request and result (3 messages), it saw {len(model.seen[1])}"


def test_graph_plain_text_is_end_turn():
    """On the graph, a plain-text reply ends after one model node with end_turn."""
    got, order = run_graph("Hello", registry([]), Scripted([reply({"text": "Hello. How can I help?"})]))
    assert order == ["model"], f"plain text must go straight from model to END, nodes ran: {order!r}"
    assert got["stopped_reason"] == "end_turn" and got["answer"] == "Hello. How can I help?", f"got {got!r}"


def test_graph_step_limit():
    """On the graph, a model that never stops ends with max_steps after exactly max_steps model calls."""
    model = Scripted([reply(use("sql_query", sql="SELECT 1"))])
    got, order = run_graph("Count the orders.", registry([]), model, max_steps=3)
    assert order.count("model") == 3, f"max_steps=3 allows 3 model calls, the model node ran {order.count('model')} times"
    assert got["stopped_reason"] == "max_steps" and got["answer"] == "", f"expected max_steps with an empty answer, got {got!r}"
    assert len(got["steps"]) == 3 and got["input_tokens"] == 300, \
        f"expected 3 steps and 300 input tokens, got {len(got['steps'])} and {got['input_tokens']}"


def test_graph_refuses_risky_tool_then_reports():
    """On the graph, a risky tool is refused by default and a later plain reply still ends with end_turn."""
    log = []
    model = Scripted([reply(use("add_ticket_note", ticket_id=2, note="escalated")),
                      reply({"text": "I could not save the note."})])
    got, order = run_graph("Leave a note.", registry(log), model)
    assert log == [], f"the risky tool ran without approval: {log!r}"
    assert got["steps"][0]["result"] == REFUSED and got["steps"][0]["ok"] is False, f"got {got['steps']!r}"
    assert got["stopped_reason"] == "end_turn", \
        f"the last message is the assistant's text, so the reason is end_turn, got {got['stopped_reason']!r}"
