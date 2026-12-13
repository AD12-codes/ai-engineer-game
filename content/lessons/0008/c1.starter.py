# Lesson 8, challenge 1: the two text helpers of ragdocs/ingest.py.
import re


def clean_text(text: str) -> str:
    """Normalise whitespace: single spaces, paragraphs separated by one blank line."""
    raise NotImplementedError("five steps, in the order the brief gives them")


def slugify(name: str) -> str:
    """'Master Direction (KYC) 2016' -> 'master-direction-kyc-2016'."""
    raise NotImplementedError("lower-case, one re.sub, then strip the dashes")
