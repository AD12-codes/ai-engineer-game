from challenge import Block, CallResult, Listing, Tool, ToolRegistry, ToolSpec, _bridge, register_mcp_tools

DRAFT = "https://json-schema.org/draft/2020-12/schema"


class FakeClient:
    """A synchronous stand-in for the MCP client. It records every call it receives."""

    def __init__(self, label, specs, answers):
        self.label = label
        self.specs = specs
        self.answers = answers      # tool name -> function(args) -> CallResult
        self.calls = []

    def list_tools(self):
        return Listing(tools=self.specs)

    def call_tool(self, name, args):
        self.calls.append((name, args))
        return self.answers[name](args)


def find_files(args):
    return CallResult([Block("text", "clean/fema-2024.json\nclean/kyc-2016.json")])


def search_docs(args):
    if not 1 <= args.get("k", 5) <= 20:
        return CallResult([Block("text", f"k must be between 1 and 20, got {args['k']}")], is_error=True)
    return CallResult([Block("text", "[1] KYC Direction, 2016 (kyc-2016#3) score=0.91")])


def docs_server():
    specs = [
        ToolSpec("find_files", "List files under the documents folder whose path matches a glob pattern.",
                 {"$schema": DRAFT, "type": "object", "properties": {"pattern": {"type": "string"}}, "required": ["pattern"]}),
        ToolSpec("search_docs", "Search the document corpus.",
                 {"$schema": DRAFT, "type": "object",
                  "properties": {"query": {"type": "string"}, "k": {"type": "integer"}}, "required": ["query"]}),
    ]
    return FakeClient("docs", specs, {"find_files": find_files, "search_docs": search_docs})


def test_bridge_returns_the_text():
    """The bridged function passes its keyword arguments as one dict and returns the text."""
    client = docs_server()
    call = _bridge(client, "find_files")
    assert callable(call), f"_bridge must return a function, got {call!r}"
    got = call(pattern="clean/*.json")
    assert client.calls == [("find_files", {"pattern": "clean/*.json"})], \
        f"expected one call_tool('find_files', {{'pattern': 'clean/*.json'}}), the client saw {client.calls!r}"
    assert got == "clean/fema-2024.json\nclean/kyc-2016.json", f"expected the block's text, got {got!r}"


def test_bridge_joins_text_blocks_only():
    """Several text blocks are joined with newlines and non-text blocks are skipped."""
    mixed = lambda args: CallResult([Block("text", "first"), Block("image"), Block("text", "second")])
    client = FakeClient("mixed", [], {"report": mixed})
    got = _bridge(client, "report")()
    assert got == "first\nsecond", f"expected 'first\\nsecond', got {got!r}"


def test_bridge_raises_on_is_error():
    """A result with is_error raises RuntimeError carrying the server's text."""
    call = _bridge(docs_server(), "search_docs")
    try:
        got = call(query="KYC", k=99)
    except RuntimeError as exc:
        assert str(exc) == "k must be between 1 and 20, got 99", f"the RuntimeError should carry the text, got {str(exc)!r}"
    else:
        raise AssertionError(f"expected RuntimeError for is_error=True, but the call returned {got!r}")


def test_register_returns_names_and_fills_the_registry():
    """Every listed tool is registered, earlier tools stay, and the names come back in order."""
    registry = ToolRegistry()
    registry.register(Tool("sql_query", "Run a SELECT.", {"type": "object"}, lambda sql: "[]"))
    names = register_mcp_tools(docs_server(), registry)
    assert names == ["find_files", "search_docs"], f"expected ['find_files', 'search_docs'], got {names!r}"
    assert registry.names() == ["sql_query", "find_files", "search_docs"], \
        f"the registry should hold the old tool and the two new ones, it holds {registry.names()!r}"
    tool = registry.get("search_docs")
    assert tool.description == "Search the document corpus.", f"the description comes from the spec, got {tool.description!r}"
    assert tool.risky is False, "MCP tools are registered with risky=False here"


def test_schema_loses_dollar_schema_only():
    """The registered schema has no $schema key, and the spec's own dict is left alone."""
    client = docs_server()
    registry = ToolRegistry()
    register_mcp_tools(client, registry)
    got = registry.get("find_files").input_schema
    want = {"type": "object", "properties": {"pattern": {"type": "string"}}, "required": ["pattern"]}
    assert got == want, f"expected the schema without '$schema': {want!r}, got {got!r}"
    assert "$schema" in client.specs[0].input_schema, "build a new dict: the spec's own input_schema must not be changed"


def test_missing_description_becomes_empty_string():
    """A spec whose description is None is registered with ''."""
    client = FakeClient("bare", [ToolSpec("ping", None, {"type": "object"})], {"ping": lambda a: CallResult([Block("text", "pong")])})
    registry = ToolRegistry()
    register_mcp_tools(client, registry)
    got = registry.get("ping").description
    assert got == "", f"a None description should become '', got {got!r}"


def test_each_tool_calls_its_own_name():
    """With two tools from one server, each registered function reaches its own tool."""
    client = docs_server()
    registry = ToolRegistry()
    register_mcp_tools(client, registry)
    text, ok = registry.call("find_files", {"pattern": "clean/*.json"})
    assert client.calls == [("find_files", {"pattern": "clean/*.json"})], \
        f"find_files must call the tool 'find_files', the client saw {client.calls!r}. Did a closure capture the loop variable?"
    assert (text, ok) == ("clean/fema-2024.json\nclean/kyc-2016.json", True), f"got {(text, ok)!r}"


def test_error_reaches_the_registry_as_not_ok():
    """An MCP error comes out of registry.call as ('error: RuntimeError: ...', False)."""
    registry = ToolRegistry()
    register_mcp_tools(docs_server(), registry)
    got = registry.call("search_docs", {"query": "KYC", "k": 99})
    want = ("error: RuntimeError: k must be between 1 and 20, got 99", False)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_two_servers_one_registry():
    """Tools from two servers share a registry and each call reaches the right server."""
    docs = docs_server()
    calendar = FakeClient("calendar", [ToolSpec("next_event", "The next event in the calendar.", {"type": "object"})],
                          {"next_event": lambda args: CallResult([Block("text", "AIF-C01 exam, Saturday 10:00")])})
    registry = ToolRegistry()
    register_mcp_tools(docs, registry)
    register_mcp_tools(calendar, registry)
    assert registry.call("next_event", {"after": "today"}) == ("AIF-C01 exam, Saturday 10:00", True)
    assert registry.call("search_docs", {"query": "KYC"})[1] is True
    assert calendar.calls == [("next_event", {"after": "today"})], f"the calendar server should see only its own tool, it saw {calendar.calls!r}"
    assert docs.calls == [("search_docs", {"query": "KYC"})], f"the docs server should see only its own tool, it saw {docs.calls!r}"
