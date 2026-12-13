from challenge import Tool, ToolRegistry

QUERY_SCHEMA = {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}
SQL_SCHEMA = {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}


def web_search(query: str) -> str:
    return f"results for {query}"


def sql_query(sql: str) -> str:
    if not sql.lower().startswith("select"):
        raise ValueError("only SELECT statements are allowed")
    return '{"columns": ["n"], "rows": [[8]], "truncated": false}'


def make_registry():
    registry = ToolRegistry()
    registry.register(Tool("sql_query", "Run one read-only SELECT against the shop database.", SQL_SCHEMA, sql_query))
    registry.register(Tool("web_search", "Search the public web.", QUERY_SCHEMA, web_search))
    return registry


def call(registry, name, args):
    """registry.call must never raise; turn a raise into a readable test failure."""
    try:
        return registry.call(name, args)
    except Exception as exc:
        raise AssertionError(f"call({name!r}, {args!r}) raised {type(exc).__name__}: {exc}. It must return (text, False) instead.")


def test_specs_have_the_converse_shape():
    """specs() gives one toolSpec per tool, in registration order, with the schema under inputSchema.json."""
    got = make_registry().specs()
    want = [
        {"toolSpec": {"name": "sql_query", "description": "Run one read-only SELECT against the shop database.",
                      "inputSchema": {"json": SQL_SCHEMA}}},
        {"toolSpec": {"name": "web_search", "description": "Search the public web.",
                      "inputSchema": {"json": QUERY_SCHEMA}}},
    ]
    assert got == want, f"expected {want!r}\n\ngot {got!r}"


def test_specs_leave_out_the_function():
    """The model gets name, description and schema only: no fn, no risky flag."""
    spec = make_registry().specs()[0]["toolSpec"]
    assert sorted(spec) == ["description", "inputSchema", "name"], f"toolSpec keys should be name, description, inputSchema; got {sorted(spec)!r}"


def test_call_runs_the_tool_with_keyword_arguments():
    """call spreads the args dict into the function and returns (its text, True)."""
    got = call(make_registry(), "web_search", {"query": "BlueKite courier delays"})
    assert got == ("results for BlueKite courier delays", True), f"got {got!r}"


def test_unknown_tool_lists_what_exists():
    """An unknown name returns an error text naming the tool and listing the available ones, with ok False."""
    got = call(make_registry(), "send_email", {"to": "a@example.com"})
    want = ("error: unknown tool 'send_email'. Available: sql_query, web_search", False)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_tool_exception_becomes_text():
    """A tool that raises gives ("error: ValueError: <message>", False) instead of an exception."""
    got = call(make_registry(), "sql_query", {"sql": "DELETE FROM tickets"})
    want = ("error: ValueError: only SELECT statements are allowed", False)
    assert got == want, f"expected {want!r}, got {got!r}"


def test_wrong_argument_names_become_text():
    """If the model invents an argument name, the TypeError comes back as text with ok False."""
    text, ok = call(make_registry(), "sql_query", {"query": "SELECT 1"})
    assert ok is False, "a call with the wrong argument name did not succeed, so ok must be False"
    assert text.startswith("error: TypeError: "), f"expected the text to start with 'error: TypeError: ', got {text!r}"
    assert "query" in text, f"Python's message names the unexpected argument; pass it on. Got {text!r}"


def test_registry_still_works_after_a_failure():
    """After a failed call the same registry answers the corrected call."""
    registry = make_registry()
    call(registry, "sql_query", {"sql": "DROP TABLE orders"})
    got = call(registry, "sql_query", {"sql": "SELECT count(*) AS n FROM orders"})
    assert got == ('{"columns": ["n"], "rows": [[8]], "truncated": false}', True), f"got {got!r}"
