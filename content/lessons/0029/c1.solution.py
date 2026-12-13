"""Lesson 29, challenge 1: a tiny state-graph runner, the core of what LangGraph does.

Reference solution.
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
    merged = dict(state)  # a shallow copy: the caller's dict is left alone
    for key, value in patch.items():
        if key in reducers:
            merged[key] = reducers[key](state[key], value)
        else:
            merged[key] = value
    return merged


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
        current = self.edges[START]
        steps = 0
        while current != END:
            if steps >= recursion_limit:
                raise GraphRecursionError(f"recursion limit of {recursion_limit} reached without hitting END")
            patch = self.nodes[current](state)
            state = apply_patch(state, patch, self.reducers)
            steps += 1
            if current in self.routers:
                current = self.routers[current](state)  # decided from the state AFTER the patch
            else:
                current = self.edges[current]
        return state
