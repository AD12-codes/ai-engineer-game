"""Lesson 28, challenge 2: a blocking agent and an async MCP client, on two threads.

Reference solution.
"""
import asyncio
from collections.abc import Callable
from dataclasses import dataclass


# --- The registry from lesson 24 (given) ---------------------------------

@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable[..., str]
    risky: bool = False


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        """Run a tool. Returns (text for the model, ok). Never raises."""
        tool = self._tools.get(name)
        if tool is None:
            return f"error: unknown tool {name!r}. Available: {', '.join(self._tools)}", False
        try:
            return tool.fn(**args), True
        except Exception as exc:
            return f"error: {type(exc).__name__}: {exc}", False


# --- The shapes the MCP client hands back (given) -------------------------

@dataclass
class ToolSpec:
    name: str
    description: str | None
    input_schema: dict


@dataclass
class Listing:
    tools: list[ToolSpec]


@dataclass
class Block:
    type: str
    text: str = ""


@dataclass
class CallResult:
    content: list[Block]
    is_error: bool = False


def result_text(result: CallResult) -> str:
    """Join the text blocks. Raises RuntimeError(text) when the server flagged an error."""
    text = "\n".join(block.text for block in result.content if block.type == "text")
    if result.is_error:
        raise RuntimeError(text)
    return text


# --- Your code ------------------------------------------------------------

def _bridge(client, loop: asyncio.AbstractEventLoop, name: str, timeout: float = 30.0) -> Callable[..., str]:
    """A plain function that runs the async call on the event loop and waits for it."""
    def call(**args) -> str:
        future = asyncio.run_coroutine_threadsafe(client.call_tool(name, args), loop)
        result = future.result(timeout=timeout)
        return result_text(result)

    return call


async def run_with_mcp(client, registry: ToolRegistry, agent: Callable, timeout: float = 30.0):
    """Register the server's tools, then run the blocking agent(registry) in a worker thread."""
    loop = asyncio.get_running_loop()
    listing = await client.list_tools()
    for spec in listing.tools:
        schema = {key: value for key, value in spec.input_schema.items() if key != "$schema"}
        registry.register(Tool(spec.name, spec.description or "", schema,
                               _bridge(client, loop, spec.name, timeout)))
    # The agent blocks, so it gets its own thread and the loop stays free.
    return await asyncio.to_thread(agent, registry)
