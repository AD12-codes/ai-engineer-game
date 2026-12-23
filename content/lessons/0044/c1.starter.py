# Lesson 44, challenge 1: the three rules of IAM policy evaluation.
# Replace each NotImplementedError with your code. Keep the signatures.
from fnmatch import fnmatchcase


def matches(pattern: str, value: str) -> bool:
    """True when value fits pattern; * stands for any run of characters. Case-sensitive."""
    raise NotImplementedError("fnmatchcase(value, pattern): mind the order of the arguments")


def statement_matches(statement: dict, action: str, resource: str) -> bool:
    """True when one of the statement's actions and one of its resources both match."""
    raise NotImplementedError("turn a single string into a one-item list, then use any() twice")


def decide(statements: list[dict], action: str, resource: str) -> str:
    """'explicit deny', 'allow' or 'implicit deny', by the three rules."""
    raise NotImplementedError("collect the effects of the matching statements; Deny wins, then Allow")
