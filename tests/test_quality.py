"""Model-independent regressions for prompt enhancement and safe output."""

import json
from threading import Event

import pytest

from app.ai.conversation.interview import Memory, is_echo, run
from app.ai.prompt_engine.profiles import Profiles
from app.core.config import Settings


def generate(folder, text, replies, **options):
    class Model:
        def load(self, *args):
            pass

        def complete(self, guide, content, stop, schema, stream):
            assert "interviewing the user" not in guide
            assert stream is None
            return replies.pop(0)

    return run(
        Model(),
        Profiles(folder),
        Settings(**options),
        Memory(),
        text,
        "turn",
        Event(),
        lambda _: None,
        pytest.fail,
    )


def test_echo_never_reaches_preview(tmp_path):
    source = "Please build a Python study timer."
    assert is_echo(source, "Build a Python study timer!")
    with pytest.raises(ValueError, match="repeated"):
        generate(tmp_path, source, [source, source])


def test_enhance_in_place_without_interview(tmp_path):
    source = "Make a timer in Python. No accounts."
    improved = json.dumps(
        dict(
            objective="Build a Python study timer.",
            instructions=[
                "Display the remaining time in minutes and seconds.",
                "Stop at zero and make the end of a session clear.",
                "Add recurring payments.",
            ],
            deliverable="Provide runnable code and instructions to check that the countdown stops at zero.",
        )
    )
    result = generate(tmp_path, source, [source, improved])
    assert "No accounts" in result.prompt and "payments" not in result.prompt
    assert "- Display" in result.prompt and "deliverable" not in result.prompt
    assert len(result.conversation_history) == 1 and not result.question


def test_short_requested_output(tmp_path):
    result = generate(
        tmp_path,
        "Give me one short image prompt about a forest.",
        ["Photograph a misty pine forest in soft dawn light."],
    )
    assert result.category == "Image" and not result.question


def test_editing_does_not_change_verbatim_request(tmp_path):
    text = "Keep this sentence unchanged."
    assert generate(tmp_path, text, [text]).prompt == text


def test_broken_structured_output_retries_plain_text(tmp_path):
    valid = "Create a dental clinic homepage. Show hours, services and contact details near the top. Make the main contact action easy to find on a phone. Supply the finished page and check that each navigation link reaches its intended section."
    result = generate(tmp_path, "Make a dental website", ["{", "Prompt: " + valid])
    assert result.prompt == valid


def test_spoken_correction_and_scope():
    from app.ai.conversation.interview import PromptDraft, resolve_duration

    assert (
        resolve_duration("25 minutes, actually 30, then rest")
        == "30 minutes, then rest"
    )
    assert resolve_duration("2 days, make that 3 weeks") == "3 weeks"
    draft = PromptDraft(
        objective="Create a dental website.",
        instructions=[
            "Allow access to dental records.",
            "Deliver in 7 days.",
            "Show clinic hours.",
            "Check mobile navigation.",
        ],
        deliverable="Supply a working website.",
    )
    result = draft.render("Make a dental website.")
    assert "records" not in result and "7 days" not in result
    assert "records" in draft.render("Display dental records.")
