---
tags: [ai, qa]
---
# AI RAG concepts

Part of [[ai]].

## What is reranking?

*Asked: 2026-12-23*

Reranking is a second pass over search results that reorders them by how well each one actually answers the query.

Typical two-stage retrieval:

1. **Retrieve**: vector search quickly pulls a broad set of candidates, for example the top 50 chunks. It is fast but rough, because query and documents are embedded separately and compared only by vector distance.
2. **Rerank**: a reranker model reads the query and each candidate *together*, gives each a relevance score, and the best few, for example the top 5, go to the LLM.

Why bother:
- Better relevance, because the reranker sees the query and the text side by side.
- Fewer and better chunks in the prompt, which means lower cost and less noise for the LLM.

Trade-off: an extra model call per query, so more latency and cost. That is why it runs only on the shortlist, never on the whole corpus.

Cohere Rerank is a common reranker, available on AWS through [[aws-bedrock#What is the Cohere subscription on Bedrock?]].
