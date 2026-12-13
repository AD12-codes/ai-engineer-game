from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable[..., str]
    risky: bool = False  # True for anything that writes


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[dict]:
        """The list Bedrock wants under toolConfig.tools."""
        return [
            {"toolSpec": {"name": t.name, "description": t.description, "inputSchema": {"json": t.input_schema}}}
            for t in self._tools.values()
        ]

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        """Run a tool. Returns (text for the model, ok). Never raises."""
        tool = self._tools.get(name)
        if tool is None:
            return f"error: unknown tool {name!r}. Available: {', '.join(self._tools)}", False
        try:
            return tool.fn(**args), True
        except Exception as exc:  # the model gets the message and can try again
            return f"error: {type(exc).__name__}: {exc}", False
