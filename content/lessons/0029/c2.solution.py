"""Lesson 29, challenge 2: the agent's node and routing functions.

Reference solution.
"""
from collections.abc import Callable
from dataclasses import dataclass

END = "__end__"
REFUSED = "refused: a person did not approve this action. Do not retry it."
CONFIDENCE = ("high", "medium", "low")


@dataclass
class Tool:
    name: str
    fn: Callable[..., str]
    risky: bool = False


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        tool = self._tools.get(name)
        if tool is None:
            return f"error: unknown tool {name!r}. Available: {', '.join(self._tools)}", False
        try:
            return tool.fn(**args), True
        except Exception as exc:
            return f"error: {type(exc).__name__}: {exc}", False


def deny_all(tool_name: str, args: dict) -> bool:
    return False


def validate_final(args: dict) -> dict:
    """Stand-in for FinalAnswer.model_validate. Returns a clean dict or raises ValueError."""
    if not isinstance(args.get("answer"), str):
        raise ValueError("answer: a string is required")
    if args.get("confidence") not in CONFIDENCE:
        raise ValueError("confidence: must be 'high', 'medium' or 'low'")
    return {"answer": args["answer"], "sources": list(args.get("sources", [])), "confidence": args["confidence"]}


def initial_state(task: str) -> dict:
    return {"messages": [{"role": "user", "content": [{"text": task}]}], "steps": [],
            "turns": 0, "input_tokens": 0, "output_tokens": 0, "final": None}


def tools_node(state: dict, tools: ToolRegistry, confirm: Callable[[str, dict], bool] = deny_all) -> dict:
    """Run every tool the last message asked for. The inner loop of run_agent, returning a patch."""
    steps, results, final = [], [], None
    for block in state["messages"][-1]["content"]:
        if "toolUse" not in block:
            continue
        use = block["toolUse"]
        name, args = use["name"], use["input"]
        if name == "final_answer":
            try:
                final = validate_final(args)
                break
            except ValueError as exc:
                text, ok = f"error: final_answer did not match the schema: {exc}", False
        else:
            tool = tools.get(name)
            if tool is not None and tool.risky and not confirm(name, args):
                text, ok = REFUSED, False
            else:
                text, ok = tools.call(name, args)
        steps.append({"tool": name, "args": args, "result": text, "ok": ok})
        results.append({"toolResult": {"toolUseId": use["toolUseId"], "content": [{"text": text}],
                                       "status": "success" if ok else "error"}})
    if final is not None:
        return {"steps": steps, "final": final}
    return {"steps": steps, "messages": [{"role": "user", "content": results}]}


# --- Your code ------------------------------------------------------------

def model_node(state: dict, model: Callable[[list, list], dict], specs: list) -> dict:
    """Call the model once. Returns a patch: messages, turns, input_tokens, output_tokens."""
    response = model(state["messages"], specs)
    return {
        "messages": [response["output"]["message"]],
        "turns": state["turns"] + 1,
        "input_tokens": state["input_tokens"] + response["usage"]["inputTokens"],
        "output_tokens": state["output_tokens"] + response["usage"]["outputTokens"],
    }


def after_model(state: dict) -> str:
    """'tools' if the last message asks for a tool, otherwise END."""
    wants_tool = any("toolUse" in block for block in state["messages"][-1]["content"])
    return "tools" if wants_tool else END


def after_tools(state: dict, max_steps: int) -> str:
    """END if there is a final answer or the step limit is reached, otherwise 'model'."""
    if state["final"] is not None or state["turns"] >= max_steps:
        return END
    return "model"


def result_from_state(state: dict) -> dict:
    """The final state as the result run_agent returns, with the right stopped_reason."""
    final, last = state["final"], state["messages"][-1]
    if final is not None:
        reason, answer, sources, confidence = "final_answer", final["answer"], final["sources"], final["confidence"]
    elif last["role"] == "assistant":
        reason, sources, confidence = "end_turn", [], None
        answer = "".join(block.get("text", "") for block in last["content"])
    else:
        reason, answer, sources, confidence = "max_steps", "", [], None
    return {"answer": answer, "sources": sources, "confidence": confidence, "steps": state["steps"],
            "stopped_reason": reason, "input_tokens": state["input_tokens"],
            "output_tokens": state["output_tokens"]}
