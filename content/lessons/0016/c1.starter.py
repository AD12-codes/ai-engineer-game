# Lesson 16, challenge 1: read the judge's verdict.
# Replace each NotImplementedError with your code. Keep the signatures.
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
        raise NotImplementedError("count the supported claims and divide by len(self.claims)")


def extract_json(text: str) -> str:
    """Models often wrap JSON in prose or a code fence. Keep the outermost {...}."""
    raise NotImplementedError("find the first { and the last }, or raise ValueError")


def parse_faithfulness(reply: str) -> Faithfulness:
    """Turn the judge's reply into a Faithfulness, or raise ValueError if it does not fit."""
    raise NotImplementedError("extract_json, json.loads, check the shape, build the Claims")
