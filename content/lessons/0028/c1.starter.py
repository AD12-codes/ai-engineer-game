"""Lesson 28, challenge 1: put an MCP server's tools into the ToolRegistry.

The client is synchronous here. Write _bridge and register_mcp_tools.
"""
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
    type: str          # "text", "image", ...
    text: str = ""


@dataclass
class CallResult:
    content: list[Block]
    is_error: bool = False


# --- Your code ------------------------------------------------------------

def _bridge(client, name: str) -> Callable[..., str]:
    """A plain function call(**args) -> str that runs the MCP tool called name."""
    raise NotImplementedError("return an inner function that calls client.call_tool(name, args)")


def register_mcp_tools(client, registry: ToolRegistry) -> list[str]:
    """Register every tool the server lists. Returns their names."""
    raise NotImplementedError("one Tool per spec: drop '$schema', description or '', fn from _bridge")
