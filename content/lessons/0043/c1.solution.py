from dataclasses import dataclass

ABSTAIN = "I don't know based on the provided documents."


@dataclass(frozen=True)
class Verdict:
    blocked: bool
    text: str
    grounding: float | None
    relevance: float | None
    masked: list[str]


def read_verdict(answer: str, response: dict) -> Verdict:
    """Reduce an ApplyGuardrail response to a Verdict."""
    scores: dict[str, float] = {}
    blocked = False
    masked: list[str] = []
    for assessment in response["assessments"]:
        for check in assessment.get("contextualGroundingPolicy", {}).get("filters", []):
            scores[check["type"]] = check["score"]
            blocked = blocked or check["action"] == "BLOCKED"
        for entity in assessment.get("sensitiveInformationPolicy", {}).get("piiEntities", []):
            if entity["action"] == "ANONYMIZED":
                masked.append(entity["type"])
            blocked = blocked or entity["action"] == "BLOCKED"
    intervened = response["action"] == "GUARDRAIL_INTERVENED"
    text = response["outputs"][-1]["text"] if intervened and response["outputs"] else answer
    return Verdict(blocked, text, scores.get("GROUNDING"), scores.get("RELEVANCE"), masked)


def apply_guard(response: dict, question: str, sources: list[str], guard) -> dict:
    """Ask the guard about an answer our own rule accepted, and apply its verdict."""
    if guard is None or response["abstained"]:
        return response
    verdict = guard(question, sources, response["answer"])
    response["grounding"] = verdict.grounding
    if verdict.blocked:
        response["answer"], response["citations"], response["abstained"] = ABSTAIN, [], True
    else:
        response["answer"] = verdict.text
    return response
