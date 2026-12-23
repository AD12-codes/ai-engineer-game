from challenge import parse_args, tool_spec


def rag_search(query: str, k: int = 3) -> str:
    """Search the user's document collection and return the best passages.

    Args:
        query: What to look for, in plain words.
        k: How many passages to return, from 1 to 10.

    Returns:
        The passages as numbered text.
    """
    return ""


def bare(query, k=3):
    return "x"


def schema(fn):
    return tool_spec(fn)["inputSchema"]["json"]


def test_parse_args_reads_the_lines_under_args():
    """Each 'name: description' line under 'Args:' becomes an entry, up to the first blank line."""
    doc = "Search things.\n\nArgs:\n    query: What to look for.\n    k: How many.\n\nReturns:\n    text: not an argument"
    got = parse_args(doc)
    want = {"query": "What to look for.", "k": "How many."}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_parse_args_edge_cases():
    """No 'Args:' section gives {}, and a description keeps its own colons."""
    assert parse_args("Just a summary.") == {}, "a docstring without 'Args:' has no parameter descriptions"
    got = parse_args("Args:\n    when: A time, as HH:MM:SS.")
    assert got == {"when": "A time, as HH:MM:SS."}, f"split at the first colon only; got {got!r}"


def test_name_and_description():
    """The name is the function's name and the description is the first line of the docstring."""
    spec = tool_spec(rag_search)
    assert spec["name"] == "rag_search", f"expected 'rag_search', got {spec['name']!r}"
    want = "Search the user's document collection and return the best passages."
    assert spec["description"] == want, f"expected the first docstring line, got {spec['description']!r}"


def test_types_come_from_the_annotations():
    """str becomes "string" and int becomes "integer"; float and bool map to "number" and "boolean"."""
    properties = schema(rag_search)["properties"]
    assert properties["query"]["type"] == "string", f"query is annotated str, got {properties['query'].get('type')!r}"
    assert properties["k"]["type"] == "integer", f"k is annotated int, got {properties['k'].get('type')!r}"

    def mixed(ratio: float, loud: bool, tags: list):
        """Mixed."""

    props = schema(mixed)["properties"]
    assert props["ratio"]["type"] == "number" and props["loud"]["type"] == "boolean", f"got {props!r}"
    assert "type" not in props["tags"], f"a type that is not in JSON_TYPES gets no 'type' key, got {props['tags']!r}"


def test_defaults_decide_what_is_required():
    """A parameter without a default is required; one with a default carries it and is optional."""
    json_schema = schema(rag_search)
    assert json_schema["required"] == ["query"], f"expected ['query'], got {json_schema['required']!r}"
    assert json_schema["properties"]["k"]["default"] == 3, "k has the default 3"
    assert "default" not in json_schema["properties"]["query"], "query has no default, so no 'default' key"
    assert json_schema["type"] == "object", "the schema's own type is 'object'"


def test_the_whole_spec():
    """The complete specification for rag_search, with every key in place."""
    want = {
        "name": "rag_search",
        "description": "Search the user's document collection and return the best passages.",
        "inputSchema": {"json": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to look for, in plain words."},
                "k": {"type": "integer", "description": "How many passages to return, from 1 to 10.", "default": 3},
            },
            "required": ["query"],
        }},
    }
    got = tool_spec(rag_search)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_a_bare_function_still_gets_a_spec():
    """No docstring and no annotations: the name is the description and parameters get a placeholder."""
    got = tool_spec(bare)
    want = {
        "name": "bare",
        "description": "bare",
        "inputSchema": {"json": {
            "type": "object",
            "properties": {"query": {"description": "Parameter query"}, "k": {"description": "Parameter k", "default": 3}},
            "required": ["query"],
        }},
    }
    assert got == want, f"expected {want!r}, got {got!r}"
