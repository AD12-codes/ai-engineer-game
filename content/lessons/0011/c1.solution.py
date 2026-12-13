import os
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int


def generate(
    system: str, user: str, *, model_id: str | None = None, max_tokens: int = 1024, client
) -> LLMResult:
    """Send one Converse request and read the text and token counts out of the response."""
    response = client.converse(
        modelId=model_id or os.environ["BEDROCK_MODEL_ID"],
        system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        inferenceConfig={"maxTokens": max_tokens},
    )
    blocks = response["output"]["message"]["content"]
    text = "".join(block["text"] for block in blocks if "text" in block)
    usage = response["usage"]
    return LLMResult(text=text, input_tokens=usage["inputTokens"], output_tokens=usage["outputTokens"])
