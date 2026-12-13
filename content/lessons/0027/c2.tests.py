import json

from challenge import PROTOCOL_VERSION, SERVER_INFO, TOOLS, handle, handle_line


def call(request_id, name, **arguments):
    return {"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
            "params": {"name": name, "arguments": arguments}}


def test_initialize_announces_the_server():
    """initialize is answered with the protocol version, the tools capability and the server's name."""
    got = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                  "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                             "clientInfo": {"name": "by-hand", "version": "0.0.1"}}})
    want = {"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": PROTOCOL_VERSION,
                                                  "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_tools_list_returns_the_tools():
    """tools/list is answered with {"tools": TOOLS} under the request's id."""
    got = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert got == {"jsonrpc": "2.0", "id": 2, "result": {"tools": TOOLS}}, \
        f"expected a result holding TOOLS with id 2, got {got!r}"


def test_tools_call_returns_text_content():
    """A good tools/call gives a text content block and isError False."""
    got = handle(call(3, "search_docs", query="periodic updation", k=1))
    assert got is not None and "result" in got, f"expected a result response, got {got!r}"
    assert got["id"] == 3, f"the response must carry the request's id 3, got {got['id']!r}"
    text = ("[1] Master Direction - Know Your Customer (KYC) Direction, 2016 (kyc-2016#3) score=0.91\n"
            "source: https://example.org/rbi/kyc-2016\n"
            "Regulated entities shall carry out periodic updation of KYC at least once in every two years "
            "for high risk customers.")
    want = {"content": [{"type": "text", "text": text}], "isError": False}
    assert got["result"] == want, f"expected {want!r}, got {got['result']!r}"


def test_notification_gets_no_response():
    """A message without an id is a notification and returns None, even for an unknown method."""
    got = handle({"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert got is None, f"notifications/initialized must not be answered, got {got!r}"
    got = handle({"jsonrpc": "2.0", "method": "notifications/made_up"})
    assert got is None, f"an unknown notification is still not answered, got {got!r}"


def test_unknown_method_is_minus_32601():
    """A request for a method the server does not have is error -32601."""
    got = handle({"jsonrpc": "2.0", "id": 7, "method": "tools/lisst"})
    want = {"jsonrpc": "2.0", "id": 7, "error": {"code": -32601, "message": "Method not found"}}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_unknown_tool_is_a_protocol_error():
    """tools/call for a tool that does not exist is error -32602, not a result."""
    got = handle(call(6, "goodbye"))
    want = {"jsonrpc": "2.0", "id": 6, "error": {"code": -32602, "message": "tool not found"}}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_tool_failure_is_a_result_with_is_error():
    """A tool that raises gives a normal result with the message as text and isError True."""
    got = handle(call(5, "search_docs", query="KYC", k=99))
    want = {"jsonrpc": "2.0", "id": 5,
            "result": {"content": [{"type": "text", "text": "k must be between 1 and 20, got 99"}], "isError": True}}
    assert got == want, f"expected {want!r}, got {got!r}"


def test_missing_argument_is_a_tool_failure_too():
    """A missing required argument (and missing arguments altogether) is isError True, not a crash."""
    got = handle(call(8, "search_docs", k=3))
    assert got is not None and "result" in got, f"expected a result with isError True, got {got!r}"
    assert got["result"]["isError"] is True, f"a TypeError from the tool is a tool failure, got {got['result']!r}"
    assert "query" in got["result"]["content"][0]["text"], \
        f"the text should be Python's own message naming 'query', got {got['result']['content'][0]['text']!r}"
    got = handle({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "search_docs"}})
    assert got is not None and got.get("result", {}).get("isError") is True, \
        f"params without 'arguments' means no arguments: expected isError True, got {got!r}"


def test_id_zero_is_a_request():
    """An id of 0 is a real id, so the request is answered."""
    got = handle({"jsonrpc": "2.0", "id": 0, "method": "tools/list"})
    assert got is not None, "id 0 is a request, not a notification: check for the key, not for truthiness"
    assert got["id"] == 0, f"the response must carry id 0, got {got['id']!r}"


def test_a_whole_session_line_by_line():
    """Four lines in, three lines out: the handshake notification is the silent one."""
    lines = [
        '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"by-hand","version":"0.0.1"}}}',
        '{"jsonrpc":"2.0","method":"notifications/initialized"}',
        '{"jsonrpc":"2.0","id":2,"method":"tools/list"}',
        '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_docs","arguments":{"query":"zebra"}}}',
    ]
    out = [handle_line(line) for line in lines]
    assert out[1] is None, f"the notification must produce no line, got {out[1]!r}"
    replies = [json.loads(line) for line in out if line is not None]
    assert [r["id"] for r in replies] == [1, 2, 3], f"expected replies for ids 1, 2, 3, got {[r.get('id') for r in replies]!r}"
    assert out[3] == '{"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"No results."}],"isError":false}}', \
        f"the last line should be the lesson's result shape, got {out[3]!r}"
