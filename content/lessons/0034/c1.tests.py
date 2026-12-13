import json

from challenge import category, group_errors, report


def label(intent="refund", priority="high", product="PayLeaf"):
    return {"intent": intent, "priority": priority, "product": product, "summary": "A short summary."}


def reply(**fields):
    return json.dumps(label(**fields))


def test_a_correct_reply_is_ok():
    """A reply with the right intent and priority is 'ok', even when product and summary differ."""
    got = category(label(), reply())
    assert got == "ok", f"expected 'ok', got {got!r}"
    other = json.dumps({"intent": "refund", "priority": "high", "product": None, "summary": "Different words."})
    got = category(label(), other)
    assert got == "ok", f"only intent and priority decide the category; expected 'ok', got {got!r}"


def test_cut_off_and_wrapped_replies_are_not_json():
    """A reply cut off mid-object, one with prose around the object and an empty reply are all 'not_json'."""
    cut = reply()[:-12]
    assert category(label(), cut) == "not_json", f"a cut-off object should be 'not_json', got {category(label(), cut)!r}"
    prose = "Sure! Here is the JSON:\n" + reply()
    assert category(label(), prose) == "not_json", f"prose before the object should be 'not_json', got {category(label(), prose)!r}"
    assert category(label(), "") == "not_json", "an empty reply should be 'not_json'"


def test_valid_json_off_schema_is_bad_schema():
    """Valid JSON with an invented intent, a missing key or the wrong shape is 'bad_schema'."""
    invented = reply(intent="question")
    assert category(label(intent="how_to"), invented) == "bad_schema", (
        f"'question' is not in the intent list, expected 'bad_schema', got {category(label(intent='how_to'), invented)!r}"
    )
    missing = json.dumps({"intent": "refund", "priority": "high", "summary": "No product key."})
    assert category(label(), missing) == "bad_schema", "a missing key is 'bad_schema'"
    assert category(label(), "[1, 2, 3]") == "bad_schema", "a JSON list parses as JSON but is not the object, so 'bad_schema'"


def test_wrong_intent_names_gold_then_predicted():
    """A wrong intent gives 'intent: GOLD -> PREDICTED'."""
    got = category(label(intent="refund"), reply(intent="billing"))
    assert got == "intent: refund -> billing", f"expected 'intent: refund -> billing' (gold first), got {got!r}"


def test_wrong_priority_names_gold_then_predicted():
    """A right intent with a wrong priority gives 'priority: GOLD -> PREDICTED'."""
    got = category(label(priority="high"), reply(priority="medium"))
    assert got == "priority: high -> medium", f"expected 'priority: high -> medium', got {got!r}"


def test_intent_is_checked_before_priority():
    """When intent and priority are both wrong, the category is the intent error."""
    got = category(label(intent="refund", priority="high"), reply(intent="billing", priority="low"))
    assert got == "intent: refund -> billing", f"one reply gets one category, intent first; got {got!r}"


def test_group_errors_collects_ids_in_gold_order():
    """group_errors maps each category to its ids, in gold order, and a missing prediction is 'not_json'."""
    gold = {
        "t1": label(intent="refund"),
        "t2": label(intent="how_to", priority="low"),
        "t3": label(intent="refund", priority="low"),
        "t4": label(),
        "t5": label(intent="billing"),
    }
    preds = {
        "t1": reply(intent="billing", priority="medium"),
        "t2": reply(intent="question", priority="low"),
        "t3": reply(intent="billing", priority="low"),
        "t4": reply(),
    }
    got = group_errors(gold, preds)
    want = {
        "intent: refund -> billing": ["t1", "t3"],
        "bad_schema": ["t2"],
        "ok": ["t4"],
        "not_json": ["t5"],
    }
    assert got == want, f"expected {want!r}, got {got!r}"
    assert sum(len(ids) for ids in got.values()) == len(gold), "every gold id must be in exactly one group"


def test_report_sorts_by_count_and_formats():
    """report lists the groups largest first with the count right-aligned in four characters."""
    groups = {
        "not_json": ["a", "b", "c", "d"],
        "ok": [f"k{i}" for i in range(15)],
        "bad_schema": ["e", "f"],
        "intent: refund -> billing": ["g", "h"],
        "priority: high -> medium": ["i", "j"],
    }
    got = report(groups)
    want = [
        "  15  ok",
        "   4  not_json",
        "   2  bad_schema",
        "   2  intent: refund -> billing",
        "   2  priority: high -> medium",
    ]
    assert got == want, f"expected {want!r}, got {got!r}"


def test_report_of_a_planted_confusion():
    """End to end: a model that calls most refunds billing shows that confusion at the top of the errors."""
    gold, preds = {}, {}
    for i in range(10):
        gold[f"r{i}"] = label(intent="refund", priority="low")
        preds[f"r{i}"] = reply(intent="billing" if i < 6 else "refund", priority="low")
    for i in range(5):
        gold[f"h{i}"] = label(intent="how_to", priority="high")
        preds[f"h{i}"] = reply(intent="how_to", priority="medium" if i < 2 else "high")
    got = report(group_errors(gold, preds))
    want = ["   7  ok", "   6  intent: refund -> billing", "   2  priority: high -> medium"]
    assert got == want, f"expected {want!r}, got {got!r}"
    assert report({}) == [], "no groups means no lines"
