# Lesson 11, challenge 2: the prompt, a fake model, and Pipeline.ask.
from collections.abc import Callable
from dataclasses import dataclass, field

SYSTEM = "Answer the question using only the numbered sources in the user message."


@dataclass(kw_only=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    source: str
    text: str


@dataclass(frozen=True)
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int


@dataclass(kw_only=True)
class AskResponse:
    answer: str
    citations: list = field(default_factory=list)
    abstained: bool
    latency_ms: int
    input_tokens: int
    output_tokens: int


def build_user_prompt(question: str, chunks: list[Chunk]) -> str:
    """Numbered sources, then the question."""
    raise NotImplementedError('enumerate(chunks, start=1), "\\n\\n".join(...), then one f-string around it')


class FakeLLM:
    """Stands in for llm.generate. Returns a fixed reply and remembers the prompts."""

    def __init__(self, reply: str):
        raise NotImplementedError("store the reply and an empty list of calls")

    def __call__(self, system: str, user: str) -> LLMResult:
        raise NotImplementedError("record (system, user), return an LLMResult with len // 4 token counts")


@dataclass
class Pipeline:
    search: Callable[[str, int], list[Chunk]]
    generate: Callable[[str, str], LLMResult]

    def ask(self, question: str, k: int = 5) -> AskResponse:
        """Retrieve, build the prompt, call the model, wrap the result."""
        raise NotImplementedError("self.search, then self.generate(SYSTEM, build_user_prompt(...)), then AskResponse(...)")
