"""Lesson 27, challenge 2: dispatch JSON-RPC messages the way an MCP server does.

Reference solution.
"""
import json

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {"name": "docs-mcp", "version": "0.1.0"}

# A tiny stand-in for ragdocs.
CORPUS = [
    {"chunk_id": "kyc-2016#3", "title": "Master Direction - Know Your Customer (KYC) Direction, 2016",
     "source": "https://example.org/rbi/kyc-2016", "score": 0.91,
     "text": "Regulated entities shall carry out periodic updation of KYC at least once in every two years for high risk customers."},
    {"chunk_id": "fema-2024#1", "title": "Foreign Exchange Management Regulations, 2024",
     "source": "https://example.org/rbi/fema-2024", "score": 0.72,
     "text": "Authorised dealers shall report KYC exceptions for foreign exchange transactions."},
]


def search_docs(query: str, k: int = 5) -> str:
    """Search the corpus. Raises ValueError for a bad k, as the Rust tool returns BadK."""
    if not 1 <= k <= 20:
        raise ValueError(f"k must be between 1 and 20, got {k}")
    hits = [doc for doc in CORPUS if query.lower() in doc["text"].lower()][:k]
    if not hits:
        return "No results."
    return "\n\n".join(
        f"[{n}] {hit['title']} ({hit['chunk_id']}) score={hit['score']:.2f}\nsource: {hit['source']}\n{hit['text']}"
        for n, hit in enumerate(hits, start=1)
    )


TOOLS = [{
    "name": "search_docs",
    "description": "Search the document corpus. Returns numbered passages with title, chunk id and source URL.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "What to look for, in plain words."},
            "k": {"type": "integer", "description": "How many passages to return (1 to 20). Defaults to 5."},
        },
        "required": ["query"],
    },
}]

FUNCTIONS = {"search_docs": search_docs}


def result(request_id, value: dict) -> dict:
    """A JSON-RPC success response."""
    return {"jsonrpc": "2.0", "id": request_id, "result": value}


def error(request_id, code: int, text: str) -> dict:
    """A JSON-RPC error response."""
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": text}}


def handle(message: dict) -> dict | None:
    """Answer one JSON-RPC message. Returns the response, or None for a notification."""
    if "id" not in message:
        return None  # a notification: never answered, not even with an error
    request_id = message["id"]
    method = message.get("method")
    params = message.get("params", {})

    if method == "initialize":
        return result(request_id, {"protocolVersion": PROTOCOL_VERSION,
                                   "capabilities": {"tools": {}},
                                   "serverInfo": SERVER_INFO})
    if method == "tools/list":
        return result(request_id, {"tools": TOOLS})
    if method == "tools/call":
        fn = FUNCTIONS.get(params.get("name"))
        if fn is None:
            return error(request_id, -32602, "tool not found")  # protocol error
        try:
            text, is_error = fn(**params.get("arguments", {})), False
        except Exception as exc:  # tool execution error: the model gets to read it
            text, is_error = str(exc), True
        return result(request_id, {"content": [{"type": "text", "text": text}], "isError": is_error})
    return error(request_id, -32601, "Method not found")


def handle_line(line: str) -> str | None:
    """One line in, one line out (or None). This is the stdio transport's framing."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        return json.dumps(error(None, -32700, "Parse error"), separators=(",", ":"))
    response = handle(message)
    return None if response is None else json.dumps(response, separators=(",", ":"))
