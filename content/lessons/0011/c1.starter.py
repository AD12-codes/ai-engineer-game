# Lesson 11, challenge 1: llm.generate, the wrapper around Bedrock Converse.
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
    raise NotImplementedError("client.converse(modelId=..., system=..., messages=..., inferenceConfig=...), then read the dict")
