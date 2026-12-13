IM_START = "<|im_start|>"
IM_END = "<|im_end|>"


def render(messages: list[dict], add_generation_prompt: bool = False) -> str:
    """ChatML text for a list of messages; optionally end with the opening of the assistant's turn."""
    text = ""
    for m in messages:
        text += f"{IM_START}{m['role']}\n{m['content']}{IM_END}\n"
    if add_generation_prompt:
        text += f"{IM_START}assistant\n"
    return text


def prompt_for_predict(messages: list[dict]) -> str:
    """The prompt for one dataset row: system and user only, ending where the assistant begins."""
    return render(messages[:2], add_generation_prompt=True)


def assistant_mask(messages: list[dict]) -> list[bool]:
    """One flag per character of render(messages): True for assistant content and its closing marker."""
    mask: list[bool] = []
    for m in messages:
        header = f"{IM_START}{m['role']}\n"
        body = m["content"] + IM_END
        mask += [False] * len(header)
        mask += [m["role"] == "assistant"] * len(body)
        mask += [False]  # the newline after <|im_end|>
    return mask
