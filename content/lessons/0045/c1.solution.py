import inspect

JSON_TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}


def parse_args(doc: str) -> dict[str, str]:
    """The 'name: description' lines under 'Args:' in a docstring."""
    lines = [line.strip() for line in doc.splitlines()]
    if "Args:" not in lines:
        return {}
    described = {}
    for line in lines[lines.index("Args:") + 1:]:
        if not line:
            break
        name, _, description = line.partition(":")
        described[name.strip()] = description.strip()
    return described


def tool_spec(fn) -> dict:
    """The Converse tool specification for a function."""
    doc = inspect.getdoc(fn) or ""
    described = parse_args(doc)
    properties, required = {}, []
    for name, parameter in inspect.signature(fn).parameters.items():
        prop = {}
        if parameter.annotation in JSON_TYPES:
            prop["type"] = JSON_TYPES[parameter.annotation]
        prop["description"] = described.get(name, f"Parameter {name}")
        if parameter.default is inspect.Parameter.empty:
            required.append(name)
        else:
            prop["default"] = parameter.default
        properties[name] = prop
    return {
        "name": fn.__name__,
        "description": doc.splitlines()[0].strip() if doc else fn.__name__,
        "inputSchema": {"json": {"type": "object", "properties": properties, "required": required}},
    }
