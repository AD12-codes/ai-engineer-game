# Writing missions for the game

One folder per lesson: `content/lessons/NNNN/`. The lesson itself stays in `../ai-engineer/lessons/NNNN-*.html` and is never edited from here. A mission adds graded practice to it: code challenges, an exam, and a worked solution for everything.

`content/lessons/0003/` is the model to copy. Check your work with `node tools/verify-content.mjs NNNN`.

## The learner

A JavaScript / TypeScript developer learning Rust and Python to become an AI engineer. Rust at "first enum and match", Python at small scripts. Explain by contrast with TypeScript where it helps. The purpose is learning: every explanation must teach the idea, not just state the answer.

## Files

```
lesson.json        title, summary, concepts, challenges (id, kind, title, hints), exam
c1.brief.md        the task, shown above the editor
c1.starter.py|rs   what the learner starts from
c1.solution.py|rs  reference solution
c1.tests.py|rs     the tests that grade it
c1.explain.md      the worked explanation, shown with the solution
c2.*               a second challenge (optional; at most 3)
```

### lesson.json

```json
{
  "title": "Same as the lesson's h1",
  "summary": "One sentence: what the lesson builds and the idea behind it.",
  "concepts": ["3 to 6 short phrases"],
  "challenges": [
    { "id": "c1", "kind": "python", "title": "Short imperative title", "hints": ["nudge", "stronger", "nearly the answer"] }
  ],
  "exam": [
    { "q": "Markdown question", "options": ["A", "B", "C", "D"], "answer": 2, "explain": "Markdown" }
  ]
}
```

`kind` is `python` or `rust`. (`env` exists only for lesson 1's toolbox check: it has `requires: [{ "tool": "rustc", "doc": "...", "fix": "...", "optional": false }]` and only `brief.md` and `explain.md`. Tools known to the runner: python, rustc, cargo, uv, git, docker, aws, node.)

## Challenges

- 1 or 2 per lesson (3 at most). Each is a small kata that isolates **the core idea the lesson teaches**, shrunk until it runs with no network, no model download, no AWS, no Docker and no GPU.
- **Standard library only.** Python: nothing to `pip install` (no numpy, pydantic, fastapi, qdrant, boto3, torch). Rust: the file is compiled alone with `rustc --edition 2021 --test`, so no crates (no serde, tokio, axum, pyo3, anyhow, clap). When the lesson's subject is a library, test the logic underneath it: the chunking arithmetic, the rank-fusion formula, the recall and MRR maths, the tool-calling loop driven by a scripted fake model, the SSE line framing, the percentile calculation, the prompt assembly, the JSON-RPC dispatch (in Python, where `json` is in the standard library), the error enum and `?` plumbing, the trait a real crate would ask you to implement.
- Choose the language the lesson is about. A Rust lesson gets at least one Rust challenge. A lesson with both gets one of each when that is natural.
- Use the lesson's own names, signatures and behaviour where the lesson fixes them (also see `../ai-engineer/_build/SPEC.md`), so the kata is practice for the real code, not a different design.
- Size: 10 to 40 lines for the learner to write, 15 to 30 minutes. Not a retyping exercise: the brief gives signatures, rules and examples, never the body.
- **brief.md**: what to build, exact signatures, the rules, 1 to 3 worked examples with values, and any edge cases the tests check. Say what may be assumed. No solution code.
- **starter**: signatures with docs and a placeholder body. It must compile (Rust: `todo!("...")`) or import (Python: `raise NotImplementedError("...")`) so the learner sees failing tests, not a crash. Give helper code that is not the point of the exercise.
- **hints**: 2 or 3, each stronger than the last. Each hint costs the learner 10 points, so make each one worth it. The last may show a key line, not the whole solution.
- **solution**: the clearest correct version, in the style the lesson teaches. It must pass every test.
- **explain.md**: 250 to 600 words. Walk through the solution: why this shape, what each non-obvious line does, the mistake most people make, the TypeScript contrast where there is one, and how this piece is used in the real project. Use `##` headings and fenced code.

### Tests

At least 4 tests per challenge, ordered easy to hard, each checking one behaviour, with a failure message that tells the learner what was expected and what they returned. Cover the edge cases the brief names. Every test has a one-sentence description the learner reads in the results list.

Python (`c1.tests.py`): plain functions named `test_*` with a docstring, using `assert ..., "message"`. Import from the learner's module, which is always called `challenge`.

```python
from challenge import chunk

def test_short_text_is_one_chunk():
    """Text shorter than the size comes back as a single chunk."""
    got = chunk("hello", size=10, overlap=2)
    assert got == ["hello"], f"expected ['hello'], got {got!r}"
```

Rust (`c1.tests.rs`): one `#[cfg(test)] mod tests` with `use super::*;`. It is appended to the learner's file. Put a `///` sentence above each `#[test]`.

```rust
#[cfg(test)]
mod tests {
    use super::*;

    /// norm(&[3, 4]) is 5.
    #[test]
    fn norm_is_the_length() {
        let got = norm(&[3.0, 4.0]);
        assert!((got - 5.0).abs() < 1e-5, "norm gave {got}, expected 5");
    }
}
```

Tests must be deterministic and fast (the whole file under 2 seconds): no clock, no randomness without a fixed seed, no network, no files outside a temp dir. Compare floats with a tolerance.

## Exam

5 or 6 questions per lesson, 4 options each, one right.

- Test understanding, not recall of a word: "what happens when", "which fix", "why", "which line", read-this-code. At least two questions show code or output.
- Write new questions. Do not copy the lesson's own "Check yourself" quiz (the learner has just done it); cover the same ideas from a different angle. One question may reach back to an earlier lesson.
- Wrong options must be plausible: real misconceptions, ideally the TypeScript habit that does not carry over. No joke options, no "all of the above".
- Put the right answer in different positions across the exam, and keep options about the same length.
- **explain**: 2 to 5 sentences. Why the right answer is right **and** why the most tempting wrong ones are wrong.
- Facts must be right. Only state what the lesson, the Rust Book, official docs or the code itself supports. If unsure of a detail (a flag, a version, a default), leave it out or check it by running code.

## Markdown that the game renders

Paragraphs, `##` and `###` headings, `-` and `1.` lists, fenced code with a language, `inline code`, `**bold**`, `*italic*`, `[links](https://...)`. No tables, no HTML, no images.

## Style

Plain words, short sentences, British spelling to match the lessons. Address the learner as "you". No emoji. No em dashes.
