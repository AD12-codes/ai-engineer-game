# Lesson 45, challenge 1: build a tool's JSON schema from its signature and docstring.
# Replace each NotImplementedError with your code. Keep the signatures.
import inspect

JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


def parse_args(doc: str) -> dict[str, str]:
    """The 'name: description' lines under 'Args:' in a docstring."""
    raise NotImplementedError("find the 'Args:' line, then read lines until a blank one")


def tool_spec(fn) -> dict:
    """The Converse tool specification for a function."""
    raise NotImplementedError("loop over inspect.signature(fn).parameters and build one property each")
