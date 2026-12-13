# Lesson 31, challenge 1: guardrails that hold when the model is fooled.
# Replace each NotImplementedError with your code. Keep the names and signatures.
import re
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urlparse

SUSPICIOUS = re.compile(
    r"ignore (all |any )?(previous|prior|above) instructions|disregard (the |your )?(system|previous)|you are now",
    re.IGNORECASE,
)
URL = re.compile(r"https?://[^\s)\]>\"']+")


@dataclass
class Tool:
    """A tool the agent may call. `risky` marks tools that change something."""
    name: str
    fn: Callable[..., str]
    risky: bool = False


def wrap_tool_output(name: str, text: str) -> str:
    """Mark tool output as data. A closing tag inside the text is defused first."""
    raise NotImplementedError("defuse '</tool_output' in text, then put the tags around it")


class Guard:
    """One per run. Remembers whether untrusted text with instructions in it has been read."""

    def __init__(self, allowed_hosts: set[str]):
        self.allowed_hosts = allowed_hosts
        self.tainted = False
        self.flags: list[str] = []

    def registry(self, tools: dict[str, Tool], allowed: list[str]) -> dict[str, Callable[..., str]]:
        """Allow-list the tools for this task and put a check around each one."""
        raise NotImplementedError("return {name: guarded function} for the allowed names only")

    def _guard(self, tool: Tool) -> Callable[..., str]:
        """Return a function that checks, runs the tool, looks for an injection and wraps the result."""
        def call(**args) -> str:
            raise NotImplementedError("block risky tools once tainted, else run, check, wrap")
        return call

    def check_answer(self, answer: str, sources: list[str]) -> list[str]:
        """Problems with the final answer. An empty list means it can be shown."""
        raise NotImplementedError("report every URL whose hostname is not in self.allowed_hosts")
