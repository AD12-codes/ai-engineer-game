# Lesson 33, challenge 2: the chat template and the assistant-only mask.
# Replace each NotImplementedError with your code. Keep the names and signatures.

IM_START = "<|im_start|>"
IM_END = "<|im_end|>"


def render(messages: list[dict], add_generation_prompt: bool = False) -> str:
    """ChatML text for a list of messages; optionally end with the opening of the assistant's turn."""
    raise NotImplementedError("one '<|im_start|>role\\ncontent<|im_end|>\\n' block per message")


def prompt_for_predict(messages: list[dict]) -> str:
    """The prompt for one dataset row: system and user only, ending where the assistant begins."""
    raise NotImplementedError("drop the gold answer, then render with the generation prompt")


def assistant_mask(messages: list[dict]) -> list[bool]:
    """One flag per character of render(messages): True for assistant content and its closing marker."""
    raise NotImplementedError("walk the messages, extending the mask by the length of each part")
