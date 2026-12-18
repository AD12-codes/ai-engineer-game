"""Lesson 40, challenge 2: decide where a message goes next."""

# Intents where a wrong answer costs money or trust: these go to a person.
SENSITIVE_INTENTS = ("refund", "billing")
# Intents answered by looking something up for the signed-in user.
TOOL_INTENTS = ("shipping",)
# Below this confidence the label is not trusted, even after routing.
MIN_CONFIDENCE = 0.6


def choose(triage: dict | None, confidence: float, user_asked_for_human: bool,
           abstentions: int, thumbs_down: int) -> tuple[str, str]:
    """The decision before the retriever's health is taken into account."""
    if user_asked_for_human:
        return "human", "user_asked"
    if abstentions >= 2:
        return "human", "abstained_twice"
    if thumbs_down >= 2:
        return "human", "negative_feedback"
    if triage is None:
        return "retrieve", "unknown_intent"
    if confidence < MIN_CONFIDENCE:
        return "human", "low_confidence"
    if triage["priority"] == "high":
        return "human", "high_priority"
    if triage["intent"] in SENSITIVE_INTENTS:
        return "human", "sensitive_intent"
    if triage["intent"] in TOOL_INTENTS:
        return "tools", "order_lookup"
    return "retrieve", "help_centre"


def next_step(triage: dict | None, *, confidence: float = 1.0, user_asked_for_human: bool = False,
              abstentions: int = 0, thumbs_down: int = 0, retriever_up: bool = True) -> tuple[str, str]:
    """Return (path, reason). path is "human", "tools" or "retrieve"."""
    path, reason = choose(triage, confidence, user_asked_for_human, abstentions, thumbs_down)
    if path == "retrieve" and not retriever_up:
        return "human", "retriever_down"
    return path, reason
