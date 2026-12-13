import json

from challenge import parse, score

GOOD = {"intent": "refund", "priority": "high", "product": "PayLeaf", "summary": "Wants a refund."}


def reply(**changes):
    return json.dumps({**GOOD, **changes})


def gold_rows(n):
    intents = ["billing", "refund", "bug_report", "how_to", "shipping"]
    priorities = ["high", "low", "medium"]
    products = ["Notely", None, "PayLeaf"]
    return {
        f"t{i:04d}": {
            "intent": intents[i % 5], "priority": priorities[i % 3],
            "product": products[i % 3], "summary": f"Summary {i}.",
        }
        for i in range(n)
    }


def close(got, want):
    return list(got) == list(want) and all(abs(got[k] - want[k]) < 1e-9 for k in want)


def test_parse_accepts_a_clean_object():
    """parse returns the object as a dict when the reply is one JSON object that fits the schema."""
    got = parse(json.dumps(GOOD))
    assert got == GOOD, f"expected {GOOD!r}, got {got!r}"
    padded = parse("  \n" + json.dumps(GOOD) + "\n")
    assert padded == GOOD, f"whitespace around the object is stripped first; got {padded!r}"
    assert parse(reply(product=None)) == {**GOOD, "product": None}, "product may be null"


def test_parse_rejects_text_that_is_not_one_json_object():
    """Prose around the object, a cut-off object, an empty reply and a JSON list all give None."""
    cases = {
        "prose before the object": "Here is the JSON: " + json.dumps(GOOD),
        "a cut-off object": json.dumps(GOOD)[:-12],
        "an empty reply": "",
        "a JSON list": json.dumps([GOOD]),
        "a JSON string": '"refund"',
    }
    for name, raw in cases.items():
        got = parse(raw)
        assert got is None, f"{name} must give None, got {got!r}"


def test_parse_rejects_values_outside_the_lists():
    """An intent or priority that is not in the fixed lists gives None."""
    assert parse(reply(intent="payment")) is None, "'payment' is not one of INTENTS"
    assert parse(reply(priority="urgent")) is None, "'urgent' is not one of PRIORITIES"
    assert parse(reply(intent="Refund")) is None, "the lists are case-sensitive: 'Refund' is not 'refund'"


def test_parse_rejects_missing_and_extra_keys():
    """A missing key or an extra key gives None: product must be present even when it is null."""
    no_product = json.dumps({k: v for k, v in GOOD.items() if k != "product"})
    assert parse(no_product) is None, "a reply without the 'product' key must be rejected; null is allowed, absent is not"
    assert parse(reply(confidence=0.9)) is None, "an extra key such as 'confidence' must be rejected"


def test_parse_checks_types_and_summary_length():
    """product must be a string or null, and summary a string of 1 to 200 characters."""
    assert parse(reply(product=42)) is None, "product 42 is neither a string nor null"
    assert parse(reply(summary="")) is None, "an empty summary is too short"
    assert parse(reply(summary="x" * 201)) is None, "201 characters is too long"
    assert parse(reply(summary="x" * 200)) is not None, "exactly 200 characters is allowed"
    assert parse(reply(summary=None)) is None, "summary must be a string"


def test_score_perfect_predictions():
    """Gold labels fed back as predictions score 1.0 in all five columns, in the documented key order."""
    gold = gold_rows(25)
    preds = {id_: json.dumps(label) for id_, label in gold.items()}
    got = score(gold, preds)
    want = {"valid_json": 1.0, "intent": 1.0, "priority": 1.0, "product": 1.0, "exact": 1.0}
    assert close(got, want), f"expected {want!r}, got {got!r}"


def test_score_the_brief_example():
    """A wrong priority costs priority and exact; prose around the JSON costs every column."""
    gold = {
        "t1": {"intent": "refund", "priority": "high", "product": "PayLeaf", "summary": "Wants a refund."},
        "t2": {"intent": "how_to", "priority": "low", "product": None, "summary": "Asks how to export."},
    }
    preds = {
        "t1": '{"intent": "refund", "priority": "medium", "product": "payleaf", "summary": "Refund."}',
        "t2": 'Here is the JSON: {"intent": "how_to", "priority": "low", "product": null, "summary": "Export."}',
    }
    got = score(gold, preds)
    want = {"valid_json": 0.5, "intent": 0.5, "priority": 0.0, "product": 0.5, "exact": 0.0}
    assert close(got, want), f"expected {want!r}, got {got!r}"


def test_score_three_damaged_rows_of_25():
    """Of 25 rows, one wrong priority, one reply with prose and one invented intent give 0.92, 0.92, 0.88, 0.92, 0.88."""
    gold = gold_rows(25)
    preds = {id_: json.dumps(label) for id_, label in gold.items()}
    preds["t0000"] = json.dumps({**gold["t0000"], "priority": "medium"})
    preds["t0001"] = "Here is the JSON: " + preds["t0001"]
    preds["t0002"] = json.dumps({**gold["t0002"], "intent": "bug"})
    got = score(gold, preds)
    want = {"valid_json": 0.92, "intent": 0.92, "priority": 0.88, "product": 0.92, "exact": 0.88}
    assert close(got, want), f"expected {want!r} (23 valid, 22 with the right priority, out of 25), got {got!r}"


def test_score_divides_by_all_gold_rows():
    """A missing prediction counts as wrong everywhere, and extra predictions are ignored."""
    gold = gold_rows(4)
    preds = {id_: json.dumps(label) for id_, label in gold.items()}
    del preds["t0003"]
    preds["t9999"] = json.dumps(GOOD)
    got = score(gold, preds)
    want = {"valid_json": 0.75, "intent": 0.75, "priority": 0.75, "product": 0.75, "exact": 0.75}
    assert close(got, want), f"3 of 4 gold rows have a prediction, expected {want!r}, got {got!r}"


def test_score_columns_are_independent():
    """Wrong intent with the right priority counts for priority but not for intent or exact."""
    gold = gold_rows(2)
    preds = {
        "t0000": json.dumps({**gold["t0000"], "intent": "other", "product": "Something else"}),
        "t0001": json.dumps({**gold["t0001"], "product": None}),
    }
    got = score(gold, preds)
    want = {"valid_json": 1.0, "intent": 0.5, "priority": 1.0, "product": 0.5, "exact": 0.5}
    assert close(got, want), f"expected {want!r}, got {got!r}"
