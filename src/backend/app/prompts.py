"""Prompt text for summaries, drafts, and article chat. No model calls."""

MAX_SOURCE_CHARS = 14000

QUALIFICATION_RULE = "Do not drop qualifications the claim depends on."
INVENT_RULE = "Do not invent facts."
INCOMPLETE_SENTENCE = "The source text was incomplete."


def bound_source(text: str) -> tuple[str, bool]:
    if len(text) <= MAX_SOURCE_CHARS:
        return text, False
    return text[:MAX_SOURCE_CHARS], True


def summary_messages(
    *,
    extracted_text: str,
    include_instructions: str,
    skip_instructions: str,
    capture_status: str,
    truncated: bool = False,
) -> list[dict[str, str]]:
    incomplete = capture_status != "full" or truncated
    rules = [
        "You are writing a summary of the source text for one reader.",
        "Label the result as a summary.",
        "Follow the user's include instructions.",
        "Follow the user's skip instructions.",
        QUALIFICATION_RULE,
        INVENT_RULE,
        "Do not add facts that are not in the source text.",
    ]
    if incomplete:
        rules.append(INCOMPLETE_SENTENCE)
        rules.append("Say that the source text was incomplete.")
    source, _ = bound_source(extracted_text)
    user = (
        f"Include instructions:\n{include_instructions}\n\n"
        f"Skip instructions:\n{skip_instructions}\n\n"
        f"Source text:\n{source}"
    )
    return [
        {"role": "system", "content": " ".join(rules)},
        {"role": "user", "content": user},
    ]


def draft_messages(
    *,
    extracted_text: str,
    user_notes: str,
    truncated: bool = False,
) -> list[dict[str, str]]:
    """LinkedIn copy uses the article and the user's notes, and does not publish."""

    rules = [
        "Write an editable LinkedIn post draft.",
        "Label the result as a draft.",
        "Use only the article text and the user's own notes.",
        INVENT_RULE,
        "Do not add facts that are not in the article or the notes.",
        QUALIFICATION_RULE,
        "Do not publish the post.",
    ]
    if truncated:
        rules.append(INCOMPLETE_SENTENCE)
    source, _ = bound_source(extracted_text)
    notes = user_notes.strip() or "(none)"
    user = f"Article text:\n{source}\n\nUser notes:\n{notes}"
    return [
        {"role": "system", "content": " ".join(rules)},
        {"role": "user", "content": user},
    ]


def chat_messages(
    *,
    extracted_text: str,
    capture_status: str,
    user_notes: str,
    history: list[dict[str, str]],
    new_content: str,
    truncated: bool = False,
) -> list[dict[str, str]]:
    rules = [
        "Answer the user about this article.",
        "Use only the article text, the user's notes, and this conversation.",
        INVENT_RULE,
        QUALIFICATION_RULE,
    ]
    if capture_status != "full" or truncated:
        rules.append(INCOMPLETE_SENTENCE)
    source, _ = bound_source(extracted_text)
    notes = user_notes.strip() or "(none)"
    messages: list[dict[str, str]] = [
        {"role": "system", "content": " ".join(rules)},
        {
            "role": "user",
            "content": f"Article text:\n{source}\n\nUser notes:\n{notes}",
        },
        {
            "role": "assistant",
            "content": "I will stay inside that article text and those notes.",
        },
    ]
    messages.extend(history)
    messages.append({"role": "user", "content": new_content})
    return messages
