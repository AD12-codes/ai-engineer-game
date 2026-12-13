import copy
import json
import random

from challenge import SYSTEM_PROMPT, check_no_leakage, dedupe, split, to_chat


def ex(i, ticket=None, intent="billing"):
    return {
        "id": f"t{i:04d}",
        "ticket": ticket if ticket is not None else f"Ticket number {i} about my invoice.",
        "label": {"intent": intent, "priority": "low", "product": None, "summary": f"Summary {i}."},
    }


def unique_rows(n):
    return [ex(i) for i in range(n)]


def leakage_message(parts):
    try:
        check_no_leakage(parts)
    except ValueError as err:
        return str(err)
    return None


def test_dedupe_keeps_the_first_of_each_ticket():
    """dedupe drops tickets whose text differs only in case or spacing, and keeps the first one seen."""
    rows = [
        ex(1, "I was charged twice for Notely."),
        ex(2, "Where is my order?"),
        ex(3, "i was  charged twice for NOTELY."),
        ex(4, "Where is my order?"),
        ex(5, "Please cancel my plan."),
    ]
    got = [r["id"] for r in dedupe(rows)]
    assert got == ["t0001", "t0002", "t0005"], f"expected ids ['t0001', 't0002', 't0005'], got {got!r}"


def test_split_sizes_are_ten_ten_eighty():
    """254 rows split into 25 test, 25 val and 204 train."""
    parts = split(unique_rows(254))
    sizes = {name: len(rows) for name, rows in parts.items()}
    want = {"test": 25, "val": 25, "train": 204}
    assert sizes == want, f"expected sizes {want!r}, got {sizes!r}"


def test_split_uses_every_row_once():
    """Every input row lands in exactly one of the three lists."""
    rows = unique_rows(57)
    parts = split(rows)
    ids = sorted(r["id"] for part in parts.values() for r in part)
    assert ids == sorted(r["id"] for r in rows), "the three lists together must hold each row exactly once"


def test_split_is_the_seeded_shuffle():
    """The split is a shuffle by random.Random(seed): test first, then val, then train, and the input is untouched."""
    rows = unique_rows(40)
    before = copy.deepcopy(rows)
    parts = split(rows, seed=7)
    assert rows == before, "split must shuffle a copy; the caller's list changed order"
    shuffled = unique_rows(40)
    random.Random(7).shuffle(shuffled)
    want = [r["id"] for r in shuffled]
    got = [r["id"] for r in parts["test"] + parts["val"] + parts["train"]]
    assert got == want, f"expected test+val+train to be the seed-7 shuffle starting {want[:5]!r}, got {got[:5]!r}"
    assert len(parts["test"]) == 4 and len(parts["val"]) == 4, "40 rows give 4 test and 4 val"


def test_split_is_repeatable_and_seed_dependent():
    """The same seed gives the same split twice; another seed gives a different one; the default seed is 42."""
    rows = unique_rows(100)
    first = [r["id"] for r in split(rows, seed=42)["test"]]
    second = [r["id"] for r in split(rows, seed=42)["test"]]
    default = [r["id"] for r in split(rows)["test"]]
    other = [r["id"] for r in split(rows, seed=43)["test"]]
    assert first == second, "the same seed must give the same test set every time"
    assert first == default, "the default seed must be 42"
    assert first != other, "a different seed should give a different test set"


def test_tiny_dataset_has_empty_test_and_val():
    """Nine rows give no test and no val rows, because 9 // 10 is 0."""
    parts = split(unique_rows(9))
    sizes = (len(parts["test"]), len(parts["val"]), len(parts["train"]))
    assert sizes == (0, 0, 9), f"expected (0, 0, 9), got {sizes!r}"


def test_clean_split_has_no_leakage():
    """check_no_leakage returns None for a split of unique tickets."""
    parts = split(unique_rows(120))
    got = leakage_message(parts)
    assert got is None, f"unique tickets cannot leak, but ValueError said {got!r}"


def test_leakage_names_the_count_and_the_pair():
    """A ticket in both train and test raises ValueError naming how many and which two lists."""
    parts = {
        "train": [ex(1, "Refund me please."), ex(2, "My app crashes."), ex(3, "Cancel my plan.")],
        "val": [ex(4, "How do I export?")],
        "test": [ex(5, "refund  ME please."), ex(6, "MY APP CRASHES."), ex(7, "my app crashes.")],
    }
    got = leakage_message(parts)
    want = "leakage: 2 tickets are in both train and test"
    assert got == want, f"expected ValueError({want!r}), got {got!r}"


def test_skipping_dedupe_is_caught():
    """Splitting 400 rows that hold only 40 different tickets leaks, and the check reports train and val first."""
    rows = [ex(i, f"Ticket about problem {i % 40}.") for i in range(400)]
    got = leakage_message(split(rows))
    assert got is not None, "with repeats left in, copies land in several lists; expected a ValueError"
    assert got.startswith("leakage: ") and got.endswith(" tickets are in both train and val"), (
        f"train/val is checked first, so it should be the pair reported; got {got!r}"
    )
    clean = leakage_message(split(dedupe(rows)))
    assert clean is None, f"after dedupe the same data must pass, but got {clean!r}"


def test_to_chat_is_three_messages_with_compact_json():
    """to_chat gives id plus system, user and assistant messages; the label is compact JSON in FIELDS order."""
    example = {
        "id": "h0007",
        "ticket": "Charged ₹999 twice for PayLeaf!",
        "label": {"summary": "Charged ₹999 twice.", "product": "PayLeaf", "priority": "high", "intent": "billing"},
    }
    got = to_chat(example)
    assert list(got) == ["id", "messages"], f"expected the keys ['id', 'messages'], got {list(got)!r}"
    assert got["id"] == "h0007"
    roles = [m["role"] for m in got["messages"]]
    assert roles == ["system", "user", "assistant"], f"expected roles system, user, assistant; got {roles!r}"
    assert got["messages"][0]["content"] == SYSTEM_PROMPT, "the system message must be SYSTEM_PROMPT, unchanged"
    assert got["messages"][1]["content"] == "Charged ₹999 twice for PayLeaf!", "the user message is the raw ticket"
    want = '{"intent":"billing","priority":"high","product":"PayLeaf","summary":"Charged ₹999 twice."}'
    content = got["messages"][2]["content"]
    assert content == want, f"expected the assistant content {want!r}, got {content!r}"
    null_product = to_chat(ex(1))["messages"][2]["content"]
    assert json.loads(null_product)["product"] is None and '"product":null' in null_product, (
        f"a missing product is written as null, got {null_product!r}"
    )
