import json

from challenge import (ConnectError, HTTPStatusError, SYSTEM_PROMPT, TINYSERVE_MODEL,
                       triage_ticket, validate_triage)

GOOD = '{"intent":"refund","priority":"high","product":"PayLeaf","summary":"Wants a refund."}'


def replying(content, usage=None):
    """A fake `post` that answers every request with this content, and remembers the request."""
    seen = []

    def post(body):
        seen.append(body)
        reply = {"choices": [{"index": 0, "message": {"role": "assistant", "content": content}}]}
        if usage is not None:
            reply["usage"] = usage
        return reply

    post.seen = seen
    return post


def raising(exc):
    def post(body):
        raise exc
    return post


def rejects(raw):
    try:
        validate_triage(raw)
    except ValueError:
        return True
    return False


def test_validate_accepts_a_good_reply():
    """A reply with the four keys and legal values comes back as a dict; product may be null."""
    got = validate_triage(GOOD)
    assert got == {"intent": "refund", "priority": "high", "product": "PayLeaf", "summary": "Wants a refund."}, f"got {got!r}"
    got = validate_triage('  {"intent": "how_to", "priority": "low", "product": null, "summary": "Asks how to export."}\n')
    assert got["product"] is None and got["intent"] == "how_to", f"surrounding whitespace and a null product are fine, got {got!r}"


def test_validate_rejects_prose_and_non_objects():
    """Prose, or JSON that is not an object, raises ValueError."""
    assert rejects("Sure! Here is the JSON you asked for"), "prose must raise ValueError"
    assert rejects('["refund", "high"]'), "a JSON list is not a triage; raise ValueError"


def test_validate_rejects_values_outside_the_schema():
    """An intent or priority outside the fixed lists raises ValueError."""
    assert rejects('{"intent":"payment","priority":"high","product":null,"summary":"x"}'), "'payment' is not one of the eight intents"
    assert rejects('{"intent":"refund","priority":"urgent","product":null,"summary":"x"}'), "'urgent' is not a priority"


def test_validate_rejects_wrong_keys_and_bad_fields():
    """Missing keys, extra keys, a non-string product and an empty or over-long summary all raise ValueError."""
    assert rejects('{"intent":"refund","priority":"high","summary":"x"}'), "product is missing"
    assert rejects('{"intent":"refund","priority":"high","product":null,"summary":"x","confidence":0.9}'), "extra keys are forbidden"
    assert rejects('{"intent":"refund","priority":"high","product":42,"summary":"x"}'), "product must be a string or null"
    assert rejects('{"intent":"refund","priority":"high","product":null,"summary":""}'), "summary must not be empty"
    long = json.dumps({"intent": "refund", "priority": "high", "product": None, "summary": "x" * 201})
    assert rejects(long), "summary may be at most 200 characters"
    ok = json.dumps({"intent": "refund", "priority": "high", "product": None, "summary": "x" * 200})
    assert not rejects(ok), "a summary of exactly 200 characters is allowed"


def test_tool_returns_triage_with_model_and_tokens():
    """Success: the four fields plus model, input_tokens and output_tokens from usage."""
    post = replying(GOOD, usage={"prompt_tokens": 90, "completion_tokens": 30, "total_tokens": 120})
    got = triage_ticket("Refund me for PayLeaf, urgent.", post)
    want = {"intent": "refund", "priority": "high", "product": "PayLeaf", "summary": "Wants a refund.",
            "model": "tinyserve-triage", "input_tokens": 90, "output_tokens": 30}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_tool_sends_the_exact_prompt_and_the_ticket_unchanged():
    """The request carries the model id, the exact SYSTEM_PROMPT, the ticket as it is, temperature 0 and max_tokens 200."""
    post = replying(GOOD)
    ticket = "hi, I was billed twice for PayLeaf in January.  need this sorted before friday"
    triage_ticket(ticket, post)
    assert len(post.seen) == 1, f"expected exactly one request, saw {len(post.seen)}"
    body = post.seen[0]
    assert body.get("model") == TINYSERVE_MODEL, f"model should be {TINYSERVE_MODEL!r}, got {body.get('model')!r}"
    assert body.get("messages") == [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": ticket},
    ], f"messages should be the system prompt then the unchanged ticket, got {body.get('messages')!r}"
    assert body.get("temperature") == 0 and body.get("max_tokens") == 200, f"expected temperature 0 and max_tokens 200, got {body!r}"


def test_missing_usage_counts_as_zero():
    """A response without a usage block still succeeds, with both token counts 0."""
    got = triage_ticket("anything", replying(GOOD))
    assert got.get("input_tokens") == 0 and got.get("output_tokens") == 0, f"got {got!r}"


def test_invalid_reply_is_an_error_value_with_the_raw_text():
    """A reply that fails validation returns the fixed error message and the first 200 characters of the reply."""
    got = triage_ticket("garbage in", replying("Sure! Here is the JSON you asked for"))
    assert got == {"error": "tinyserve returned an invalid triage", "raw": "Sure! Here is the JSON you asked for"}, f"got {got!r}"
    got = triage_ticket("anything", replying("z" * 500))
    assert got.get("raw") == "z" * 200, f"raw should be cut to 200 characters, got {len(got.get('raw', ''))}"
    got = triage_ticket("anything", replying('{"intent":"payment","priority":"high","product":null,"summary":"x"}'))
    assert got.get("error") == "tinyserve returned an invalid triage", f"an unknown intent is an invalid triage, got {got!r}"


def test_no_retry_on_an_invalid_reply():
    """An invalid reply is reported after one request: at temperature 0 a retry would return the same text."""
    post = replying("not json")
    triage_ticket("anything", post)
    assert len(post.seen) == 1, f"expected one request and no retry, saw {len(post.seen)}"


def test_server_problems_name_the_exception():
    """A refused connection or an error status returns 'tinyserve unavailable: <ExceptionName>'."""
    got = triage_ticket("anything", raising(ConnectError("connection refused")))
    assert got == {"error": "tinyserve unavailable: ConnectError"}, f"got {got!r}"
    got = triage_ticket("anything", raising(HTTPStatusError("503 Service Unavailable")))
    assert got == {"error": "tinyserve unavailable: HTTPStatusError"}, f"got {got!r}"


def test_unexpected_response_shape_is_unavailable_too():
    """A response without choices, or with an empty choices list, is reported as unavailable (KeyError, IndexError)."""
    got = triage_ticket("anything", lambda body: {"detail": "not the OpenAI shape"})
    assert got == {"error": "tinyserve unavailable: KeyError"}, f"got {got!r}"
    got = triage_ticket("anything", lambda body: {"choices": []})
    assert got == {"error": "tinyserve unavailable: IndexError"}, f"got {got!r}"


def test_a_bug_is_not_swallowed():
    """Only the listed exception types become error values: a NameError from a typo still surfaces."""
    try:
        got = triage_ticket("anything", raising(NameError("name 'respnse' is not defined")))
    except NameError:
        return
    raise AssertionError(f"a NameError is a bug in the code, not a server problem; it must not be turned into {got!r}. Name the exception types you catch.")
