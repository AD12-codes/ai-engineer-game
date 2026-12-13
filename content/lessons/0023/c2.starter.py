# Lesson 23, challenge 2: check a messages list before you send it.
# Replace the NotImplementedError with your code. Keep the signature.


def unanswered(messages: list[dict]) -> list[str]:
    """The toolUseIds that were requested but not answered in the very next message."""
    raise NotImplementedError("for each assistant message, compare its toolUse ids with the toolResult ids in the next message")
