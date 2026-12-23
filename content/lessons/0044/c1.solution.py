from fnmatch import fnmatchcase


def matches(pattern: str, value: str) -> bool:
    """True when value fits pattern; * stands for any run of characters. Case-sensitive."""
    return fnmatchcase(value, pattern)


def as_list(item: str | list[str]) -> list[str]:
    return [item] if isinstance(item, str) else item


def statement_matches(statement: dict, action: str, resource: str) -> bool:
    """True when one of the statement's actions and one of its resources both match."""
    action_fits = any(matches(pattern.lower(), action.lower()) for pattern in as_list(statement["Action"]))
    resource_fits = any(matches(pattern, resource) for pattern in as_list(statement["Resource"]))
    return action_fits and resource_fits


def decide(statements: list[dict], action: str, resource: str) -> str:
    """'explicit deny', 'allow' or 'implicit deny', by the three rules."""
    effects = {s["Effect"] for s in statements if statement_matches(s, action, resource)}
    if "Deny" in effects:
        return "explicit deny"
    if "Allow" in effects:
        return "allow"
    return "implicit deny"
