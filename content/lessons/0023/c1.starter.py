# Lesson 23, challenge 1: the tool-calling loop.
# Replace the NotImplementedError in run_loop with your code. The rest is given.
from collections.abc import Callable

# (messages, tools) -> a Converse response dict
Model = Callable[[list[dict], list[dict]], dict]

RAG_SEARCH_SPEC = {
    "toolSpec": {
        "name": "rag_search",
        "description": "Search the document corpus. Returns passages with a title and source URL.",
        "inputSchema": {"json": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to look for, in plain words."},
                "k": {"type": "integer", "description": "How many passages (default 5)."},
            },
            "required": ["query"],
        }},
    }
}

# A stand-in for the ragdocs service, so the kata needs no network.
PASSAGES = [
    {"chunk_id": "kyc-2016#3", "title": "Master Direction - Know Your Customer (KYC)",
     "source": "https://example.org/kyc-2016",
     "text": "Periodic updation of KYC is carried out at least once every two years for high risk customers."},
    {"chunk_id": "kyc-2016#4", "title": "Master Direction - Know Your Customer (KYC)",
     "source": "https://example.org/kyc-2016",
     "text": "For medium risk customers KYC is updated once every eight years."},
    {"chunk_id": "fees-2024#1", "title": "Schedule of charges",
     "source": "https://example.org/fees-2024",
     "text": "A late payment fee of 500 rupees applies per transaction."},
]


def rag_search(query: str, k: int = 5) -> str:
    """The lesson's tool, reading from PASSAGES instead of calling ragdocs /search."""
    words = query.lower().split()
    hits = [p for p in PASSAGES if any(w in p["text"].lower() for w in words)][:k]
    if not hits:
        return "No results."
    return "\n\n".join(f"[{h['chunk_id']}] {h['title']}\nsource: {h['source']}\n{h['text']}" for h in hits)


def run_loop(task: str, model: Model, max_steps: int = 8) -> str:
    """Call the model until it answers in text, running rag_search whenever it asks.

    Raises RuntimeError if the model is still asking for tools after max_steps calls.
    """
    messages = [{"role": "user", "content": [{"text": task}]}]
    raise NotImplementedError("call the model, append its message, then either return the text or answer every toolUse")
