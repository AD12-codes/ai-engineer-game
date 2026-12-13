import copy

from challenge import unanswered


def user(text):
    return {"role": "user", "content": [{"text": text}]}


def asks(*ids, say=None):
    content = [{"text": say}] if say else []
    content += [{"toolUse": {"toolUseId": i, "name": "rag_search", "input": {"query": "KYC"}}} for i in ids]
    return {"role": "assistant", "content": content}


def results(*ids):
    return {"role": "user", "content": [
        {"toolResult": {"toolUseId": i, "content": [{"text": "No results."}], "status": "success"}} for i in ids
    ]}


def answer(text):
    return {"role": "assistant", "content": [{"text": text}]}


def test_text_only_conversation_has_nothing_to_answer():
    """A task and a text answer contain no tool requests: the result is an empty list."""
    got = unanswered([user("How often is KYC updated?"), answer("Every two years.")])
    assert got == [], f"expected [], got {got!r}"


def test_complete_round_trip_is_fully_answered():
    """The lesson's four messages (task, toolUse, toolResult, answer) leave nothing unanswered."""
    messages = [user("task"), asks("tu_1"), results("tu_1"), answer("done")]
    got = unanswered(messages)
    assert got == [], f"tu_1 is answered by the next message; expected [], got {got!r}"


def test_request_at_the_end_is_unanswered():
    """A toolUse in the last message has no result yet, so its id is returned."""
    got = unanswered([user("task"), asks("tu_1")])
    assert got == ["tu_1"], f"expected ['tu_1'], got {got!r}"


def test_wrong_id_does_not_count():
    """A result with a different toolUseId does not answer the request."""
    got = unanswered([user("task"), asks("tu_1"), results("tu_9"), answer("done")])
    assert got == ["tu_1"], f"the result is for tu_9, so tu_1 is still unanswered; got {got!r}"


def test_one_of_two_requests_missing():
    """When a message asks twice and only one result comes back, the other id is reported."""
    messages = [user("task"), asks("tu_1", "tu_2", say="I will look up both."), results("tu_2"), answer("done")]
    got = unanswered(messages)
    assert got == ["tu_1"], f"expected ['tu_1'], got {got!r}"


def test_plain_text_reply_does_not_answer_a_request():
    """If the next user message is ordinary text, every request before it is unanswered, in order."""
    messages = [user("task"), asks("tu_1", "tu_2"), user("never mind, what is the fee?")]
    got = unanswered(messages)
    assert got == ["tu_1", "tu_2"], f"expected ['tu_1', 'tu_2'], got {got!r}"


def test_result_must_be_in_the_very_next_message():
    """A result that arrives two messages later is too late: the request still counts as unanswered."""
    messages = [user("task"), asks("tu_1"), user("hello?"), answer("sorry"), results("tu_1")]
    got = unanswered(messages)
    assert got == ["tu_1"], f"only the message directly after the request can answer it; got {got!r}"


def test_several_rounds_and_input_untouched():
    """Across several rounds only the missing ids are returned, in order, and the list is not changed."""
    messages = [
        user("task"), asks("tu_1"), results("tu_1"),
        asks("tu_2", "tu_3"), results("tu_3"),
        asks("tu_4"),
    ]
    before = copy.deepcopy(messages)
    got = unanswered(messages)
    assert got == ["tu_2", "tu_4"], f"expected ['tu_2', 'tu_4'], got {got!r}"
    assert messages == before, "unanswered only reads the messages; it must not change them"
