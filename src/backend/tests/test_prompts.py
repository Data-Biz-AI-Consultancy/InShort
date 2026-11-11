"""Summary prompt rules. No model call."""

from app.prompts import QUALIFICATION_RULE, summary_messages


def _prompt(**kwargs) -> str:
    defaults = {
        "extracted_text": "The lift was 2% only when the sample stayed above 500.",
        "include_instructions": "Keep the sample-size caveat.",
        "skip_instructions": "Skip the author biography.",
        "capture_status": "full",
    }
    defaults.update(kwargs)
    messages = summary_messages(**defaults)
    return "\n".join(message["content"] for message in messages)


def test_summary_prompt_contains_include_skip_and_qualification_rule():
    prompt = _prompt()
    assert "Keep the sample-size caveat." in prompt
    assert "Skip the author biography." in prompt
    assert QUALIFICATION_RULE in prompt
    assert "Do not drop qualifications the claim depends on." in prompt
    assert "Label the result as a summary." in prompt
    assert "Do not invent facts." in prompt
    assert "credit" not in prompt.lower()
    assert "source text was incomplete" not in prompt.lower()


def test_partial_and_failed_prompts_say_the_source_was_incomplete():
    for status in ("partial", "failed"):
        prompt = _prompt(capture_status=status)
        assert "source text was incomplete" in prompt.lower()
        assert QUALIFICATION_RULE in prompt
        assert "Keep the sample-size caveat." in prompt
        assert "Skip the author biography." in prompt
