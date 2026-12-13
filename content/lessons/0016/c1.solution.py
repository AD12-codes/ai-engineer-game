import json
from dataclasses import dataclass


@dataclass
class Claim:
    claim: str
    supported: bool


@dataclass
class Faithfulness:
    claims: list[Claim]

    @property
    def score(self) -> float:
        """Supported claims divided by all claims; 0.0 when there are none."""
        if not self.claims:
            return 0.0
        return sum(claim.supported for claim in self.claims) / len(self.claims)


def extract_json(text: str) -> str:
    """Models often wrap JSON in prose or a code fence. Keep the outermost {...}."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"no JSON object in judge reply: {text[:80]!r}")
    return text[start : end + 1]


def parse_faithfulness(reply: str) -> Faithfulness:
    """Turn the judge's reply into a Faithfulness, or raise ValueError if it does not fit."""
    data = json.loads(extract_json(reply))
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        raise ValueError("judge reply has no 'claims' list")
    claims = []
    for entry in data["claims"]:
        if not isinstance(entry, dict):
            raise ValueError(f"claim is not an object: {entry!r}")
        claim, supported = entry.get("claim"), entry.get("supported")
        if not isinstance(claim, str) or not isinstance(supported, bool):
            raise ValueError(f"claim has the wrong shape: {entry!r}")
        claims.append(Claim(claim=claim, supported=supported))
    return Faithfulness(claims=claims)
