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
    safe = text.replace("</tool_output", "&lt;/tool_output")
    return f'<tool_output tool="{name}">\n{safe}\n</tool_output>'


class Guard:
    """One per run. Remembers whether untrusted text with instructions in it has been read."""

    def __init__(self, allowed_hosts: set[str]):
        self.allowed_hosts = allowed_hosts
        self.tainted = False
        self.flags: list[str] = []

    def registry(self, tools: dict[str, Tool], allowed: list[str]) -> dict[str, Callable[..., str]]:
        """Allow-list the tools for this task and put a check around each one."""
        return {name: self._guard(tools[name]) for name in allowed}

    def _guard(self, tool: Tool) -> Callable[..., str]:
        """Return a function that checks, runs the tool, looks for an injection and wraps the result."""
        def call(**args) -> str:
            if tool.risky and self.tainted:
                self.flags.append(f"blocked {tool.name}: untrusted instructions were read earlier in this run")
                raise PermissionError("blocked: this run has read untrusted instructions, so writes are off")
            text = tool.fn(**args)
            if SUSPICIOUS.search(text):
                self.tainted = True
                self.flags.append(f"{tool.name} returned text that looks like an injection")
            return wrap_tool_output(tool.name, text)
        return call

    def check_answer(self, answer: str, sources: list[str]) -> list[str]:
        """Problems with the final answer. An empty list means it can be shown."""
        problems = []
        for url in URL.findall(answer + " " + " ".join(sources)):
            host = urlparse(url).hostname or ""
            if host not in self.allowed_hosts:
                problems.append(f"link to a host that is not allow-listed: {host}")
        return problems
