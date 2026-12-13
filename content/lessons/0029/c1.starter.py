"""Lesson 29, challenge 1: a tiny state-graph runner, the core of what LangGraph does.

Write apply_patch and StateGraph.invoke. The add_* methods are given.
"""
from collections.abc import Callable

START = "__start__"
END = "__end__"


class GraphRecursionError(RecursionError):
    """The graph ran recursion_limit nodes without reaching END."""


def apply_patch(state: dict, patch: dict, reducers: dict[str, Callable]) -> dict:
    """Merge a node's patch into the state and return a new dict.

    A key with a reducer becomes reducers[key](old, new). Any other key is replaced.
    """
    raise NotImplementedError("copy the state, then merge each key of the patch")


class StateGraph:
    def __init__(self, reducers: dict[str, Callable] | None = None) -> None:
        self.reducers = reducers or {}
        self.nodes: dict[str, Callable[[dict], dict]] = {}
        self.edges: dict[str, str] = {}                      # fixed edge: node -> next node
        self.routers: dict[str, Callable[[dict], str]] = {}  # conditional edge: node -> function(state) -> next node

    def add_node(self, name: str, fn: Callable[[dict], dict]) -> None:
        self.nodes[name] = fn

    def add_edge(self, source: str, target: str) -> None:
        self.edges[source] = target

    def add_conditional_edges(self, source: str, router: Callable[[dict], str]) -> None:
        self.routers[source] = router

    def invoke(self, state: dict, recursion_limit: int = 25) -> dict:
        """Run from START until END and return the final state."""
        raise NotImplementedError("loop: run the node, apply its patch, choose the next node")
