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
    return re.findall(r"[a-z0-9]+", text.lower())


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
        n = self.df[term]
        return math.log(1 + (len(self.chunks) - n + 0.5) / (n + 0.5))

    def score(self, query_terms: list[str], i: int) -> float:
        """BM25 score of chunk i for these query terms."""
        tf, length = self.tfs[i], self.lengths[i]
        total = 0.0
        for term in query_terms:
            f = tf[term]
            if f:
                norm = 1 - self.b + self.b * length / self.avg_len
                total += self.idf(term) * f * (self.k1 + 1) / (f + self.k1 * norm)
        return total

    def search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        """The k best chunks with their scores, best first. Chunks that score 0 are left out."""
        terms = tokenize(query)
        scored = [(self.score(terms, i), i) for i in range(len(self.chunks))]
        top = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))[:k]
        return [(self.chunks[i], score) for score, i in top]
