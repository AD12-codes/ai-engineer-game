import copy
import itertools

from challenge import RAG_SEARCH_SPEC, rag_search, run_loop

_ids = itertools.count(1)


def tool_use(name, **input):
    """A Converse response in which the model asks for one tool."""
    return {
        "output": {"message": {"role": "assistant", "content": [
            {"toolUse": {"toolUseId": f"tu_{next(_ids)}", "name": name, "input": input}},
        ]}},
        "stopReason": "tool_use",
        "usage": {"inputTokens": 100, "outputTokens": 20, "totalTokens": 120},
    }


def final_text(text):
    """A Converse response in which the model answers in text."""
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
        "stopReason": "end_turn",
        "usage": {"inputTokens": 100, "outputTokens": 20, "totalTokens": 120},
    }


class ScriptedModel:
    """Returns the given responses in order and records what it was sent."""

    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []
        self.tools_seen = []

    def __call__(self, messages, tools):
        self.seen.append(copy.deepcopy(messages))
        self.tools_seen.append(copy.deepcopy(tools))
        if not self.turns:
            raise AssertionError("ScriptedModel ran out of turns: the loop called the model more often than the script allows")
        return self.turns.pop(0)


def tool_results(message):
    return [b["toolResult"] for b in message["content"] if "toolResult" in b]


def test_plain_answer_needs_one_call():
    """When the model answers in text straight away, that text is returned after one model call."""
    model = ScriptedModel([final_text("KYC is updated every two years.")])
    got = run_loop("How often is KYC updated?", model)
    assert got == "KYC is updated every two years.", f"expected the model's text, got {got!r}"
    assert len(model.seen) == 1, f"expected 1 model call, got {len(model.seen)}"


def test_first_call_sends_the_task_and_the_tool_spec():
    """The first call carries one user message with the task, and the tool list [RAG_SEARCH_SPEC]."""
    model = ScriptedModel([final_text("ok")])
    run_loop("How often is KYC updated?", model)
    want = [{"role": "user", "content": [{"text": "How often is KYC updated?"}]}]
    assert model.seen[0] == want, f"first call should send {want!r}, got {model.seen[0]!r}"
    assert model.tools_seen[0] == [RAG_SEARCH_SPEC], f"the model must be given [RAG_SEARCH_SPEC], got {model.tools_seen[0]!r}"


def test_one_round_trip_is_four_messages():
    """A tool request makes a second model call whose messages have roles user, assistant, user."""
    model = ScriptedModel([
        tool_use("rag_search", query="KYC high risk", k=2),
        final_text("At least once every two years [kyc-2016#3]."),
    ])
    got = run_loop("How often do banks have to update KYC for high risk customers?", model)
    assert got == "At least once every two years [kyc-2016#3].", f"expected the final text, got {got!r}"
    assert len(model.seen) == 2, f"expected 2 model calls, got {len(model.seen)}"
    roles = [m["role"] for m in model.seen[1]]
    assert roles == ["user", "assistant", "user"], (
        f"call 2 should send the task, the model's own request and your result: "
        f"['user', 'assistant', 'user'], got {roles!r}"
    )


def test_tool_result_carries_the_id_and_the_tool_output():
    """The result block repeats the request's toolUseId and holds what rag_search returned."""
    request = tool_use("rag_search", query="late payment fee", k=1)
    use = request["output"]["message"]["content"][0]["toolUse"]
    model = ScriptedModel([request, final_text("500 rupees.")])
    run_loop("What is the late fee?", model)
    sent = model.seen[1]
    assert sent[1] == request["output"]["message"], "the assistant's message must be appended exactly as it came back"
    results = tool_results(sent[2])
    assert len(results) == 1, f"expected one toolResult block in the last message, got {sent[2]!r}"
    want = {
        "toolUseId": use["toolUseId"],
        "content": [{"text": rag_search(query="late payment fee", k=1)}],
        "status": "success",
    }
    assert results[0] == want, f"expected toolResult {want!r}, got {results[0]!r}"


def test_default_arguments_are_left_to_the_tool():
    """When the model sends only a query, rag_search is called with its own default k."""
    model = ScriptedModel([tool_use("rag_search", query="KYC"), final_text("done")])
    run_loop("Tell me about KYC", model)
    text = tool_results(model.seen[1][2])[0]["content"][0]["text"]
    assert text == rag_search(query="KYC"), "call the tool with rag_search(**use['input']) so a missing k uses the default"
    assert "[kyc-2016#4]" in text, "with the default k both KYC passages should come back"


def test_two_requests_in_one_message_get_two_results():
    """Text blocks are skipped, and two toolUse blocks are answered in one user message, in order."""
    first = tool_use("rag_search", query="KYC", k=1)
    second = tool_use("rag_search", query="fee", k=1)
    use_1 = first["output"]["message"]["content"][0]
    use_2 = second["output"]["message"]["content"][0]
    both = {
        "output": {"message": {"role": "assistant", "content": [
            {"text": "I will look up both."}, use_1, use_2,
        ]}},
        "stopReason": "tool_use",
        "usage": {"inputTokens": 100, "outputTokens": 30, "totalTokens": 130},
    }
    model = ScriptedModel([both, final_text("Both found.")])
    run_loop("KYC and fees?", model)
    sent = model.seen[1]
    assert len(sent) == 3, f"both results belong in ONE user message; expected 3 messages, got {len(sent)}"
    assert len(sent[2]["content"]) == 2, f"expected exactly two blocks (one per toolUse), got {sent[2]['content']!r}"
    ids = [r["toolUseId"] for r in tool_results(sent[2])]
    want = [use_1["toolUse"]["toolUseId"], use_2["toolUse"]["toolUseId"]]
    assert ids == want, f"expected results for {want!r} in that order, got {ids!r}"


def test_several_rounds_keep_one_growing_list():
    """Two tool rounds then an answer: three model calls, and the third sees five messages."""
    model = ScriptedModel([
        tool_use("rag_search", query="KYC high risk"),
        tool_use("rag_search", query="KYC medium risk"),
        final_text("Two years and eight years."),
    ])
    got = run_loop("Compare high and medium risk.", model)
    assert got == "Two years and eight years.", f"got {got!r}"
    assert len(model.seen) == 3, f"expected 3 model calls, got {len(model.seen)}"
    roles = [m["role"] for m in model.seen[2]]
    assert roles == ["user", "assistant", "user", "assistant", "user"], f"the whole history is sent every time; got roles {roles!r}"


def test_final_answer_joins_the_text_blocks():
    """A final message with two text blocks is returned as one string."""
    response = final_text("Every two years")
    response["output"]["message"]["content"].append({"text": " [kyc-2016#3]."})
    got = run_loop("anything", ScriptedModel([response]))
    assert got == "Every two years [kyc-2016#3].", f"expected the text blocks joined with nothing between, got {got!r}"


def test_max_steps_stops_a_model_that_never_answers():
    """A model that always asks for a tool is called max_steps times, then RuntimeError is raised."""
    calls = []

    def again(messages, tools):
        calls.append(len(messages))
        return tool_use("rag_search", query="KYC")

    try:
        run_loop("anything", again, max_steps=3)
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected RuntimeError when the model never stops asking")
    assert len(calls) == 3, f"max_steps counts model calls: expected exactly 3, got {len(calls)}"
    assert calls == [1, 3, 5], f"each call should see two more messages than the last, got lengths {calls!r}"
