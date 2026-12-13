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
    sources = "\n\n".join(
        f"[{n}] {chunk.title}\n{chunk.text}" for n, chunk in enumerate(chunks, start=1)
    )
    return f"Sources:\n\n{sources}\n\nQuestion: {question}"


class FakeLLM:
    """Stands in for llm.generate. Returns a fixed reply and remembers the prompts."""

    def __init__(self, reply: str):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def __call__(self, system: str, user: str) -> LLMResult:
        self.calls.append((system, user))
        return LLMResult(text=self.reply, input_tokens=len(user) // 4, output_tokens=len(self.reply) // 4)


@dataclass
class Pipeline:
    search: Callable[[str, int], list[Chunk]]
    generate: Callable[[str, str], LLMResult]

    def ask(self, question: str, k: int = 5) -> AskResponse:
        """Retrieve, build the prompt, call the model, wrap the result."""
        chunks = self.search(question, k)
        result = self.generate(SYSTEM, build_user_prompt(question, chunks))
        return AskResponse(
            answer=result.text,
            citations=[],
            abstained=False,
            latency_ms=0,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
        )
