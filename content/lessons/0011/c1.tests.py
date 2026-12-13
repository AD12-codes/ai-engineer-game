import os

from challenge import LLMResult, generate


def canned(blocks=None, input_tokens=12, output_tokens=3, stop="end_turn"):
    return {
        "output": {"message": {"role": "assistant", "content": blocks if blocks is not None else [{"text": "Hi."}]}},
        "stopReason": stop,
        "usage": {"inputTokens": input_tokens, "outputTokens": output_tokens, "totalTokens": input_tokens + output_tokens},
        "metrics": {"latencyMs": 210},
    }


class FakeClient:
    """Stands in for boto3's bedrock-runtime client. Records every converse call."""

    def __init__(self, response=None):
        self.response = response or canned()
        self.calls: list[dict] = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


class EnvVar:
    """Set (or remove, with value=None) an environment variable for the length of a with block."""

    def __init__(self, name, value):
        self.name, self.value = name, value

    def __enter__(self):
        self.old = os.environ.get(self.name)
        if self.value is None:
            os.environ.pop(self.name, None)
        else:
            os.environ[self.name] = self.value

    def __exit__(self, *exc):
        if self.old is None:
            os.environ.pop(self.name, None)
        else:
            os.environ[self.name] = self.old


def test_returns_text_and_token_counts():
    """A one-block response becomes LLMResult(text, input_tokens, output_tokens)."""
    client = FakeClient()
    got = generate("Be brief.", "Say hi.", model_id="example.model-v1:0", client=client)
    want = LLMResult(text="Hi.", input_tokens=12, output_tokens=3)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_sends_the_converse_request_shape():
    """converse is called once with modelId, system, messages and inferenceConfig in the service's shape."""
    client = FakeClient()
    generate("Be brief.", "Say hi.", model_id="example.model-v1:0", client=client)
    assert len(client.calls) == 1, f"expected exactly one converse call, got {len(client.calls)}"
    want = {
        "modelId": "example.model-v1:0",
        "system": [{"text": "Be brief."}],
        "messages": [{"role": "user", "content": [{"text": "Say hi."}]}],
        "inferenceConfig": {"maxTokens": 1024},
    }
    assert client.calls[0] == want, f"expected parameters:\n{want!r}\nbut received:\n{client.calls[0]!r}"


def test_max_tokens_is_the_only_inference_setting():
    """max_tokens is sent as inferenceConfig.maxTokens (camelCase), with no other setting beside it."""
    client = FakeClient()
    generate("s", "u", model_id="m", max_tokens=200, client=client)
    got = client.calls[0].get("inferenceConfig")
    assert got == {"maxTokens": 200}, f"expected {{'maxTokens': 200}}, got {got!r}. boto3 keeps the service's camelCase names."


def test_text_blocks_are_joined_and_other_blocks_skipped():
    """Text from several blocks is joined in order; a block without a "text" key is skipped."""
    blocks = [
        {"reasoningContent": {"reasoningText": {"text": "thinking..."}}},
        {"text": "The limit is "},
        {"text": "100000 rupees [1]."},
    ]
    client = FakeClient(canned(blocks, input_tokens=95, output_tokens=9))
    got = generate("s", "u", model_id="m", client=client)
    assert got.text == "The limit is 100000 rupees [1].", f"expected the two text blocks joined, got {got.text!r}"
    assert (got.input_tokens, got.output_tokens) == (95, 9), f"expected tokens (95, 9), got {(got.input_tokens, got.output_tokens)!r}"


def test_no_text_blocks_gives_empty_text():
    """A response with no text block gives text "" and still reports the tokens."""
    client = FakeClient(canned([], input_tokens=40, output_tokens=0))
    got = generate("s", "u", model_id="m", client=client)
    assert got == LLMResult(text="", input_tokens=40, output_tokens=0), f"got {got!r}"


def test_model_id_comes_from_the_environment():
    """Without a model_id argument, BEDROCK_MODEL_ID from the environment is used."""
    client = FakeClient()
    with EnvVar("BEDROCK_MODEL_ID", "env.model-v2:0"):
        generate("s", "u", client=client)
        assert client.calls[0].get("modelId") == "env.model-v2:0", f"expected the id from the environment, got {client.calls[0].get('modelId')!r}"
        generate("s", "u", model_id="explicit.model", client=client)
        assert client.calls[1].get("modelId") == "explicit.model", f"an explicit model_id must win over the environment, got {client.calls[1].get('modelId')!r}"


def test_missing_model_id_fails_loudly():
    """With no argument and no BEDROCK_MODEL_ID, generate raises KeyError before calling the client."""
    client = FakeClient()
    with EnvVar("BEDROCK_MODEL_ID", None):
        try:
            generate("s", "u", client=client)
        except KeyError:
            pass
        else:
            raise AssertionError(f"expected KeyError for a missing BEDROCK_MODEL_ID; converse was called with {client.calls!r}")
    assert client.calls == [], "the client must not be called without a model id"


def test_options_are_keyword_only():
    """generate("s", "u", "some-model") is a TypeError: everything after * must be named."""
    client = FakeClient()
    try:
        generate("s", "u", "some-model", client=client)
    except TypeError:
        return
    raise AssertionError("a third positional argument should raise TypeError; keep the bare * in the signature")
