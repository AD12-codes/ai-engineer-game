"""Lesson 25, challenge 2: check the model's final answer by hand. Reference solution."""

CONFIDENCE = ("high", "medium", "low")


def final_answer_errors(args: dict) -> list[str]:
    """Every problem with args, in the order answer, sources, confidence. [] means valid."""
    errors = []

    if "answer" not in args:
        errors.append("answer: field required")
    elif not isinstance(args["answer"], str):
        errors.append("answer: must be a string")

    sources = args.get("sources", [])
    if not isinstance(sources, list) or not all(isinstance(item, str) for item in sources):
        errors.append("sources: must be a list of strings")

    if "confidence" not in args:
        errors.append("confidence: field required")
    elif args["confidence"] not in CONFIDENCE:
        errors.append("confidence: must be 'high', 'medium' or 'low'")

    return errors


def parse_final_answer(args: dict) -> dict:
    """Return a clean {"answer", "sources", "confidence"} dict, or raise ValueError listing the errors."""
    errors = final_answer_errors(args)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "answer": args["answer"],
        "sources": list(args.get("sources", [])),  # a fresh list every time
        "confidence": args["confidence"],
    }
