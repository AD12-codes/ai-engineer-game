import copy
import operator

from challenge import END, START, GraphRecursionError, StateGraph, apply_patch


def test_patch_replaces_only_the_keys_it_names():
    """Without reducers, patched keys are replaced and every other key keeps its value."""
    got = apply_patch({"turns": 3, "final": None, "input_tokens": 300}, {"turns": 4}, {})
    want = {"turns": 4, "final": None, "input_tokens": 300}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_reducer_combines_old_and_new():
    """A key with a reducer becomes reducer(old, new); operator.add appends lists."""
    state = {"messages": ["task"], "turns": 0}
    got = apply_patch(state, {"messages": ["reply"], "turns": 1}, {"messages": operator.add})
    want = {"messages": ["task", "reply"], "turns": 1}
    assert got == want, f"expected {want!r}, got {got!r}"
    got = apply_patch({"total": 10}, {"total": 5}, {"total": max})
    assert got == {"total": 10}, f"the reducer is called as reducer(old, new): max(10, 5) is 10, got {got!r}"


def test_patch_does_not_change_the_old_state():
    """apply_patch returns a new dict and leaves the one it was given untouched."""
    state = {"messages": ["task"], "turns": 0}
    before = copy.deepcopy(state)
    got = apply_patch(state, {"messages": ["reply"], "turns": 1}, {"messages": operator.add})
    assert got is not state, "apply_patch must return a new dict, not the one it was given"
    assert state == before, f"the old state was changed: it is now {state!r}, it was {before!r}"


def test_no_reducer_means_a_list_is_replaced():
    """Without a reducer a list in the patch replaces the old list: earlier messages are gone."""
    got = apply_patch({"messages": ["task", "request"]}, {"messages": ["tool result"]}, {})
    assert got == {"messages": ["tool result"]}, \
        f"no reducer means replace, expected {{'messages': ['tool result']}}, got {got!r}"


def test_fixed_edges_run_in_order():
    """START -> a -> b -> END runs a then b and returns the merged state."""
    graph = StateGraph(reducers={"log": operator.add})
    graph.add_node("a", lambda s: {"log": ["a"], "x": 1})
    graph.add_node("b", lambda s: {"log": ["b"], "y": s["x"] + 1})
    graph.add_edge(START, "a")
    graph.add_edge("a", "b")
    graph.add_edge("b", END)
    got = graph.invoke({"log": [], "x": 0, "y": 0})
    want = {"log": ["a", "b"], "x": 1, "y": 2}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_conditional_edge_loops_until_end():
    """A router that reads the state sends the graph round again until it returns END."""
    graph = StateGraph(reducers={"log": operator.add})
    graph.add_node("count", lambda s: {"n": s["n"] + 1, "log": [f"n was {s['n']}"]})
    graph.add_edge(START, "count")
    graph.add_conditional_edges("count", lambda s: END if s["n"] >= 3 else "count")
    got = graph.invoke({"n": 0, "log": []})
    want = {"n": 3, "log": ["n was 0", "n was 1", "n was 2"]}
    assert got == want, f"expected {want!r}, got {got!r}. The router must see the state after the node's patch"


def test_invoke_leaves_the_input_alone():
    """The dict handed to invoke is unchanged afterwards, including the lists inside it."""
    graph = StateGraph(reducers={"log": operator.add})
    graph.add_node("a", lambda s: {"log": ["a"], "n": 1})
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    start = {"log": [], "n": 0}
    got = graph.invoke(start)
    assert got == {"log": ["a"], "n": 1}, f"wrong final state: {got!r}"
    assert start == {"log": [], "n": 0}, f"invoke changed its input: {start!r}"


def test_recursion_limit_stops_a_runaway_graph():
    """A graph that never reaches END raises GraphRecursionError after recursion_limit node runs."""
    runs = []
    graph = StateGraph()
    graph.add_node("spin", lambda s: runs.append(1) or {"n": s["n"] + 1})
    graph.add_edge(START, "spin")
    graph.add_edge("spin", "spin")
    try:
        got = graph.invoke({"n": 0}, recursion_limit=7)
    except GraphRecursionError:
        assert len(runs) == 7, f"with recursion_limit=7 exactly 7 nodes may run, {len(runs)} ran"
    else:
        raise AssertionError(f"expected GraphRecursionError, but invoke returned {got!r}")


def test_finishing_exactly_on_the_limit_is_fine():
    """A graph that reaches END after exactly recursion_limit node runs returns normally."""
    graph = StateGraph()
    graph.add_node("count", lambda s: {"n": s["n"] + 1})
    graph.add_edge(START, "count")
    graph.add_conditional_edges("count", lambda s: END if s["n"] >= 4 else "count")
    try:
        got = graph.invoke({"n": 0}, recursion_limit=4)
    except GraphRecursionError:
        raise AssertionError("4 node runs with recursion_limit=4 must not raise: only raise when another node would have to run")
    assert got == {"n": 4}, f"expected {{'n': 4}}, got {got!r}"


def test_the_lessons_agent_shape():
    """model and tools nodes with two conditional edges reproduce the lesson's run: model, tools, model, tools."""
    script = [["toolUse sql_query"], ["toolUse final_answer"]]

    def model(s):
        return {"messages": [script[s["turns"]]], "turns": s["turns"] + 1, "order": ["model"]}

    def tools(s):
        request = s["messages"][-1][0]
        if "final_answer" in request:
            return {"final": "3 tickets are open.", "order": ["tools"]}
        return {"messages": [["toolResult 3"]], "order": ["tools"]}

    graph = StateGraph(reducers={"messages": operator.add, "order": operator.add})
    graph.add_node("model", model)
    graph.add_node("tools", tools)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", lambda s: "tools" if "toolUse" in s["messages"][-1][0] else END)
    graph.add_conditional_edges("tools", lambda s: END if s["final"] is not None or s["turns"] >= 8 else "model")
    got = graph.invoke({"messages": [["task"]], "turns": 0, "final": None, "order": []})
    assert got["order"] == ["model", "tools", "model", "tools"], f"expected model, tools, model, tools, got {got['order']!r}"
    assert got["final"] == "3 tickets are open." and got["turns"] == 2, f"wrong final state: {got!r}"
    assert len(got["messages"]) == 4, f"task, request, result, request should be 4 messages, got {len(got['messages'])}"
