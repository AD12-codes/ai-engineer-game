"""Lesson 40, challenge 2: decide where a message goes next.

Every incoming message is labelled by a small classifier (or, when that is
unsure, by the large model), then code (not a model) picks the path: the help-centre retriever, the order tools, or a human.
"""

# Intents where a wrong answer costs money or trust: these go to a person.
SENSITIVE_INTENTS = ("refund", "billing")
# Intents answered by looking something up for the signed-in user.
TOOL_INTENTS = ("shipping",)
# Below this confidence the label is not trusted, even after routing.
MIN_CONFIDENCE = 0.6


def next_step(triage: dict | None, *, confidence: float = 1.0, user_asked_for_human: bool = False,
              abstentions: int = 0, thumbs_down: int = 0, retriever_up: bool = True) -> tuple[str, str]:
    """Return (path, reason). path is "human", "tools" or "retrieve".

    `triage` is the label dict, or None when no valid label could be had.
    """
    raise NotImplementedError("check the handover triggers in the order the brief gives, then route by intent")
