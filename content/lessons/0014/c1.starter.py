# Lesson 14, challenge 1: BM25 written out.
# Replace each NotImplementedError with your code. Keep the signatures.
import math
import re
from collections import Counter
from dataclasses import dataclass


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    source: str
    text: str


def tokenize(text: str) -> list[str]:
    """Lower-case the text and return its runs of letters and digits, in order."""
    raise NotImplementedError("lower-case, then find every run of [a-z0-9]")


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        # tfs[i][term]: how often term occurs in chunk i. A Counter gives 0 for a missing key.
        self.tfs = [Counter(tokenize(chunk.text)) for chunk in chunks]
        # lengths[i]: number of tokens in chunk i.
        self.lengths = [sum(tf.values()) for tf in self.tfs]
        self.avg_len = sum(self.lengths) / len(chunks) if chunks else 0.0
        # df[term]: number of chunks that contain term at least once.
        self.df: Counter[str] = Counter()
        for tf in self.tfs:
            self.df.update(tf.keys())

    def idf(self, term: str) -> float:
        """log(1 + (N - n + 0.5) / (n + 0.5)), N chunks in all, n of them containing term."""
        raise NotImplementedError("read n from self.df and N from len(self.chunks)")

    def score(self, query_terms: list[str], i: int) -> float:
        """BM25 score of chunk i for these query terms."""
        raise NotImplementedError("add up idf * f * (k1 + 1) / (f + k1 * norm) over the terms the chunk contains")

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        """The k best chunks with their scores, best first. Chunks that score 0 are left out."""
        raise NotImplementedError("score every chunk, drop the zeros, sort by (-score, position), cut at k")
