"""Lesson 25, challenge 1: the agent loop with a step limit, confirmation and a structured answer.

Reference solution.
"""
from dataclasses import dataclass
from typing import Callable

REFUSED = "refused: a person did not approve this action. Do not retry it."
CONFIDENCE = ("high", "medium", "low")

FINAL_ANSWER_SPEC = {"toolSpec": {
    "name": "final_answer",
    "description": "Give the final answer. Call this exactly once, when you are done.",
    "inputSchema": {"json": {
        "type": "object",
        "properties": {"answer": {"type": "string"},
                       "sources": {"type": "array", "items": {"type": "string"}},
                       "confidence": {"enum": list(CONFIDENCE)}},
        "required": ["answer", "confidence"],
    }},
}}


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable[..., str]
    risky: bool = False  # True for anything that writes


class ToolRegistry:
    """The registry from lesson 24."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def specs(self) -> list[dict]:
        return [{"toolSpec": {"name": t.name, "description": t.description, "inputSchema": {"json": t.input_schema}}}
                for t in self._tools.values()]

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        """Run a tool. Returns (text for the model, ok). Never raises."""
        tool = self._tools.get(name)
        if tool is None:
            return f"error: unknown tool {name!r}. Available: {', '.join(self._tools)}", False
        try:
            return tool.fn(**args), True
        except Exception as exc:
            return f"error: {type(exc).__name__}: {exc}", False


def deny_all(tool_name: str, args: dict) -> bool:
    """The default confirm callback: refuse everything."""
    return False


def validate_final(args: dict) -> dict:
    """Stand-in for FinalAnswer.model_validate. Returns a clean dict or raises ValueError."""
    if not isinstance(args.get("answer"), str):
        raise ValueError("answer: a string is required")
    if args.get("confidence") not in CONFIDENCE:
        raise ValueError("confidence: must be 'high', 'medium' or 'low'")
    return {"answer": args["answer"], "sources": list(args.get("sources", [])), "confidence": args["confidence"]}


def run_agent(task: str, tools: ToolRegistry, max_steps: int = 8, *,
              model: Callable[[list, list], dict],
              confirm: Callable[[str, dict], bool] = deny_all) -> dict:
    """Run the loop. Returns a dict with answer, sources, confidence, steps,
    stopped_reason, input_tokens and output_tokens."""
    specs = tools.specs() + [FINAL_ANSWER_SPEC]
    messages = [{"role": "user", "content": [{"text": task}]}]
    steps: list[dict] = []
    tokens = {"in": 0, "out": 0}

    def done(reason: str, answer: str = "", sources: list | None = None, confidence: str | None = None) -> dict:
        return {"answer": answer, "sources": sources or [], "confidence": confidence, "steps": steps,
                "stopped_reason": reason, "input_tokens": tokens["in"], "output_tokens": tokens["out"]}

    for _ in range(max_steps):
        response = model(messages, specs)
        tokens["in"] += response["usage"]["inputTokens"]
        tokens["out"] += response["usage"]["outputTokens"]
        message = response["output"]["message"]
        messages.append(message)

        uses = [block["toolUse"] for block in message["content"] if "toolUse" in block]
        if not uses:
            text = "".join(block.get("text", "") for block in message["content"])
            return done("end_turn", text)

        results = []
        for use in uses:
            name, args = use["name"], use["input"]
            if name == "final_answer":
                try:
                    final = validate_final(args)
                except ValueError as exc:
                    text, ok = f"error: final_answer did not match the schema: {exc}", False
                else:
                    return done("final_answer", final["answer"], final["sources"], final["confidence"])
            else:
                tool = tools.get(name)
                if tool is not None and tool.risky and not confirm(name, args):
                    text, ok = REFUSED, False
                else:
                    text, ok = tools.call(name, args)
            steps.append({"tool": name, "args": args, "result": text, "ok": ok})
            results.append({"toolResult": {
                "toolUseId": use["toolUseId"],
                "content": [{"text": text}],
                "status": "success" if ok else "error",
            }})
        messages.append({"role": "user", "content": results})

    return done("max_steps")
