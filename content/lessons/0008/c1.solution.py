import re


def clean_text(text: str) -> str:
    """Normalise whitespace: single spaces, paragraphs separated by one blank line."""
    text = text.replace("\r\n", "\n").replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def slugify(name: str) -> str:
    """'Master Direction (KYC) 2016' -> 'master-direction-kyc-2016'."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
