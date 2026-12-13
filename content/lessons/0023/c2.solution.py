def unanswered(messages: list[dict]) -> list[str]:
    """The toolUseIds that were requested but not answered in the very next message."""
    missing = []
    for i, message in enumerate(messages):
        if message["role"] != "assistant":
            continue
        asked = [b["toolUse"]["toolUseId"] for b in message["content"] if "toolUse" in b]
        answered = set()
        if i + 1 < len(messages) and messages[i + 1]["role"] == "user":
            answered = {b["toolResult"]["toolUseId"] for b in messages[i + 1]["content"] if "toolResult" in b}
        missing.extend(tool_id for tool_id in asked if tool_id not in answered)
    return missing
