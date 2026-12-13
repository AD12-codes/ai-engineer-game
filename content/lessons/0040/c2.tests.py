from challenge import next_step


def triage(intent, priority="medium"):
    return {"intent": intent, "priority": priority, "product": None, "summary": "A ticket."}


def test_how_to_goes_to_retrieval():
    """An ordinary how-to question is answered from the help centre."""
    got = next_step(triage("how_to"))
    assert got == ("retrieve", "help_centre"), f"expected ('retrieve', 'help_centre'), got {got!r}"
    got = next_step(triage("bug_report", "low"))
    assert got == ("retrieve", "help_centre"), f"intents with no special rule also go to retrieval, got {got!r}"


def test_shipping_goes_to_the_order_tools():
    """A shipping question is an order lookup, so it goes to the tools."""
    got = next_step(triage("shipping"))
    assert got == ("tools", "order_lookup"), f"expected ('tools', 'order_lookup'), got {got!r}"


def test_money_goes_to_a_human():
    """Refund and billing questions go to a person, whatever their priority."""
    for intent in ("refund", "billing"):
        got = next_step(triage(intent, "low"))
        assert got == ("human", "sensitive_intent"), f"{intent}: expected ('human', 'sensitive_intent'), got {got!r}"


def test_high_priority_goes_to_a_human():
    """Anything the triage model marks high priority goes to a person, and that reason wins over the intent."""
    got = next_step(triage("how_to", "high"))
    assert got == ("human", "high_priority"), f"expected ('human', 'high_priority'), got {got!r}"
    got = next_step(triage("refund", "high"))
    assert got == ("human", "high_priority"), f"priority is checked before intent, got {got!r}"


def test_low_confidence_goes_to_a_human():
    """A label the triage model is unsure about (below 0.6) is not acted on; exactly 0.6 is trusted."""
    got = next_step(triage("shipping"), confidence=0.59)
    assert got == ("human", "low_confidence"), f"expected ('human', 'low_confidence'), got {got!r}"
    got = next_step(triage("shipping"), confidence=0.6)
    assert got == ("tools", "order_lookup"), f"0.6 is not below the threshold, got {got!r}"


def test_conversation_triggers_come_first():
    """The user asking, two abstentions or two thumbs down hand over, in that order, before the intent is looked at."""
    got = next_step(triage("how_to"), user_asked_for_human=True, abstentions=3, thumbs_down=3)
    assert got == ("human", "user_asked"), f"the user's own request is the first reason, got {got!r}"
    got = next_step(triage("how_to"), abstentions=2, thumbs_down=2)
    assert got == ("human", "abstained_twice"), f"expected ('human', 'abstained_twice'), got {got!r}"
    got = next_step(triage("shipping"), thumbs_down=2)
    assert got == ("human", "negative_feedback"), f"expected ('human', 'negative_feedback'), got {got!r}"
    got = next_step(triage("how_to"), abstentions=1, thumbs_down=1)
    assert got == ("retrieve", "help_centre"), f"one abstention and one thumbs down are not enough, got {got!r}"


def test_invalid_triage_takes_the_safe_path():
    """When the small model's reply was invalid (None), the message is treated as an unknown intent and goes to retrieval."""
    got = next_step(None)
    assert got == ("retrieve", "unknown_intent"), f"expected ('retrieve', 'unknown_intent'), got {got!r}"
    got = next_step(None, confidence=0.1)
    assert got == ("retrieve", "unknown_intent"), f"there is no label, so its confidence means nothing, got {got!r}"
    got = next_step(None, user_asked_for_human=True)
    assert got == ("human", "user_asked"), f"the conversation triggers still apply, got {got!r}"


def test_retriever_down_means_handover():
    """If the path would be retrieval and the retriever is down, hand over; other paths are unaffected."""
    got = next_step(triage("how_to"), retriever_up=False)
    assert got == ("human", "retriever_down"), f"never answer from the model's memory: expected ('human', 'retriever_down'), got {got!r}"
    got = next_step(None, retriever_up=False)
    assert got == ("human", "retriever_down"), f"the unknown-intent path needs the retriever too, got {got!r}"
    got = next_step(triage("shipping"), retriever_up=False)
    assert got == ("tools", "order_lookup"), f"the order tools do not need the retriever, got {got!r}"
    got = next_step(triage("refund"), retriever_up=False)
    assert got == ("human", "sensitive_intent"), f"a handover keeps its own reason, got {got!r}"
