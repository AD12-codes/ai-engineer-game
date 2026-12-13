# Lesson 24, challenge 2: the tool registry.
# Replace each NotImplementedError with your code. Tool and the simple methods are given.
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
        raise NotImplementedError("one {'toolSpec': {...}} dict per registered tool")

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        """Run a tool. Returns (text for the model, ok). Never raises."""
        raise NotImplementedError("unknown tool, success, and any exception each give a (text, ok) pair")
