---
tags: [aws, qa]
---
# AWS Bedrock

Part of [[aws]].

## What is the Cohere subscription on Bedrock?

*Asked: 2026-12-23*

Bedrock is one API in front of models from many companies. Amazon's own models (Nova, Titan) are sold by AWS directly. Models from other companies, such as Cohere and Anthropic, are sold **through AWS Marketplace**, so the account needs a Marketplace subscription to that model before it can call it.

- The "Cohere subscription" is that Marketplace subscription for a Cohere model, for example Cohere Rerank.
- It is a one-time opt-in per model per account, not a monthly plan. Billing stays pay-per-use on the normal AWS bill.
- The IAM identity that enables it needs AWS Marketplace permissions (such as `aws-marketplace:Subscribe`). An organization policy that blocks Marketplace actions blocks the model too, usually as an access denied error.

What the Cohere model is used for here: see [[ai-rag-concept#What is reranking?]].
