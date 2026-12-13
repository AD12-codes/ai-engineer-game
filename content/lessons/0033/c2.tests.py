from challenge import assistant_mask, prompt_for_predict, render

ROW = [
    {"role": "system", "content": "Reply with JSON."},
    {"role": "user", "content": "I was charged twice."},
    {"role": "assistant", "content": '{"intent":"billing"}'},
]


def graded(messages):
    text = render(messages)
    mask = assistant_mask(messages)
    return "".join(ch for ch, keep in zip(text, mask) if keep)


def test_render_one_message():
    """One message becomes <|im_start|>role, a newline, the content, <|im_end|> and a newline."""
    got = render([{"role": "user", "content": "Hello"}])
    want = "<|im_start|>user\nHello<|im_end|>\n"
    assert got == want, f"expected {want!r}, got {got!r}"


def test_render_a_training_row():
    """A full row renders all three turns in order, including the assistant's answer."""
    got = render(ROW)
    want = (
        "<|im_start|>system\nReply with JSON.<|im_end|>\n"
        "<|im_start|>user\nI was charged twice.<|im_end|>\n"
        '<|im_start|>assistant\n{"intent":"billing"}<|im_end|>\n'
    )
    assert got == want, f"expected {want!r}, got {got!r}"


def test_generation_prompt_opens_the_assistant_turn():
    """With add_generation_prompt the text ends with an open assistant turn and no closing marker."""
    got = render(ROW[:2], add_generation_prompt=True)
    want = (
        "<|im_start|>system\nReply with JSON.<|im_end|>\n"
        "<|im_start|>user\nI was charged twice.<|im_end|>\n"
        "<|im_start|>assistant\n"
    )
    assert got == want, f"expected {want!r}, got {got!r}"
    assert render([], add_generation_prompt=True) == "<|im_start|>assistant\n", "no messages still gives the open turn"
    assert render([]) == "", "no messages and no generation prompt is the empty string"


def test_prompt_for_predict_drops_the_gold_answer():
    """prompt_for_predict keeps system and user, leaves out the gold answer and ends where the model must start."""
    got = prompt_for_predict(ROW)
    assert '{"intent":"billing"}' not in got, f"the gold answer must not be in the prompt, got {got!r}"
    assert got == render(ROW[:2], add_generation_prompt=True), f"expected system + user + open assistant turn, got {got!r}"
    assert got.endswith("<|im_start|>assistant\n"), "the prompt must end with the opening of the assistant turn"


def test_training_text_starts_with_the_predict_prompt():
    """The training text is the prediction prompt followed by the answer, so training and prediction match."""
    full = render(ROW)
    prompt = prompt_for_predict(ROW)
    assert full.startswith(prompt), "render(row) should begin with exactly the text that prompt_for_predict(row) returns"
    assert full[len(prompt):] == '{"intent":"billing"}<|im_end|>\n', f"what follows the prompt is the answer, got {full[len(prompt):]!r}"


def test_mask_has_one_flag_per_character():
    """assistant_mask returns a list of bools exactly as long as the rendered text."""
    mask = assistant_mask(ROW)
    assert isinstance(mask, list) and all(isinstance(flag, bool) for flag in mask), "the mask must be a list of bools"
    assert len(mask) == len(render(ROW)), f"expected {len(render(ROW))} flags, one per character, got {len(mask)}"


def test_mask_covers_the_answer_and_its_end_marker():
    """The True flags spell the assistant's content followed by <|im_end|>, and nothing else."""
    got = graded(ROW)
    want = '{"intent":"billing"}<|im_end|>'
    assert got == want, f"expected the graded characters to be {want!r}, got {got!r}"


def test_mask_is_all_false_without_an_assistant_turn():
    """A prompt with only system and user turns has nothing to grade."""
    mask = assistant_mask(ROW[:2])
    assert len(mask) == len(render(ROW[:2])), "the mask must still have one flag per character"
    assert not any(mask), "system and user turns are never graded, so every flag must be False"


def test_mask_handles_several_assistant_turns():
    """In a longer chat every assistant turn is graded and every user turn is not."""
    chat = [
        {"role": "user", "content": "assistant, are you there?"},
        {"role": "assistant", "content": "Yes."},
        {"role": "user", "content": "Triage this."},
        {"role": "assistant", "content": "{}"},
    ]
    got = graded(chat)
    want = "Yes.<|im_end|>{}<|im_end|>"
    assert got == want, (
        f"expected {want!r}, got {got!r}. Decide by the message's role, not by searching the text for 'assistant'."
    )
