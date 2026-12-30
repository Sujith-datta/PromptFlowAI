import sys
from dataclasses import replace
from contextlib import nullcontext
import pytest
from app.core.controller import Controller
from app.core.config import Settings
from app.integrations import desktop
from app.ai.conversation.interview import Memory, run
from app.ai.prompt_engine.profiles import Profiles
from threading import Event


@pytest.mark.parametrize(
    "text",
    [
        "Build an app.",
        "Write a poem about the moon.",
        "Make a 20-second video.",
        "Build a Python timer that works offline and runs for 30 minutes.",
    ],
)
def test_direct_by_default(text, tmp_path):
    calls = []

    class Model:
        def load(self, *args):
            pass

        def complete(self, guide, content, stop, structured, stream):
            assert text in content
            assert not structured or "instructions" in structured["properties"]
            calls.append(content)
            return (
                "Prompt: "
                + text
                + " Address the intended audience directly. Include the requested details in a clear order, show a concrete example, and check the result against the stated constraints before returning the finished work. Use the requested style throughout the final document."
            )

    stages = []
    mem = run(
        Model(),
        Profiles(tmp_path),
        Settings(),
        Memory(),
        text,
        "turn",
        Event(),
        stages.append,
        None,
    )
    assert len(calls) == 1 and stages == ["Generating"]
    assert (
        mem.prompt.startswith(text)
        and mem.prompt != text
        and mem.ready_to_generate
        and not mem.question
    )
    assert mem.target_platform == "General"


def test_never_displays_model_followup(tmp_path):
    class Model:
        def load(self, *args):
            pass

        answers = iter(["What kind of app would you like?", "Build a timer. Show the countdown and stop at zero."])

        def complete(self, *args):
            assert args[-1] is None
            return next(self.answers)

    mem = run(
        Model(),
        Profiles(tmp_path),
        Settings(),
        Memory(),
        "Make a timer",
        "turn",
        Event(),
        lambda _: None,
        pytest.fail,
    )
    assert mem.prompt.startswith("Build a timer.") and not mem.question


@pytest.fixture
def chat():
    if sys.platform != "win32":
        pytest.skip("Windows UI automation")
    from app.integrations.windows import chatgpt

    return chatgpt


def test_origin_scope(chat):
    assert chat.trusted_url("https://chatgpt.com/c/id")
    for address in [
        "http://chatgpt.com",
        "https://chatgpt.com.bad.site",
        "https://chatgpt.com@other.site",
        "https://example.org",
        "file:///chatgpt.com",
        "https://chatgpt.com:444/",
    ]:
        assert not chat.trusted_url(address)


@pytest.mark.parametrize(
    "change", ["caret", "field", "document", "window", "location", "content"]
)
def test_changed_target_is_never_pasted(chat, monkeypatch, change):
    target = chat.Composer(12, 23, 1.2, (1,), (2,), 3, 5, 0)
    altered = replace(target, **{change: 99})
    monkeypatch.setattr(chat.user, "GetAsyncKeyState", lambda _: 0)
    monkeypatch.setattr(chat, "inspect_field", lambda: (altered, ""))
    monkeypatch.setattr(chat, "temporary_text", pytest.fail)
    assert not chat.insert(target, "Draft")


def test_clipboard_change_prevents_paste(chat, monkeypatch):
    target = chat.Composer(12, 23, 1.2, (1,), (2,), 3, 5, 0)
    monkeypatch.setattr(chat.user, "GetAsyncKeyState", lambda _: 0)
    monkeypatch.setattr(chat, "inspect_field", lambda: (target, ""))
    monkeypatch.setattr(chat, "temporary_text", lambda _: nullcontext(lambda: False))
    monkeypatch.setattr(chat, "paste_once", pytest.fail)
    assert not chat.insert(target, "Draft")


def test_voice_into_chatgpt_once(chat, tmp_path, monkeypatch, qtbot):
    c = Controller(tmp_path, True)
    target = chat.Composer(12, 23, 1.2, (1,), (2,), 3, 5, 0)
    deliveries = []
    try:
        monkeypatch.setattr(desktop, "chatgpt_target", lambda: target)
        monkeypatch.setattr(
            desktop,
            "insert",
            lambda dest, draft: deliveries.append((dest, draft)) or True,
        )
        monkeypatch.setattr(c, "record", lambda: None)
        monkeypatch.setattr(c, "say", pytest.fail)
        monkeypatch.setattr(c.llm, "load", lambda *args: None)

        def complete(guide, content, stop, structured, stream):
            assert (
                "objective" in structured["properties"]
                and c.profiles.items("platforms")["ChatGPT"] in guide
            )
            return "Build an offline timer in Python. Let the user set the duration and start a countdown. Show the time remaining and make completion clear. Provide the code and verify that the countdown completes with networking disabled."

        monkeypatch.setattr(c.llm, "complete", complete)
        c.action("hold", "")
        c.handle("done", ("speech", "Build a Python timer that works offline."))
        qtbot.waitUntil(lambda: not c.busy, timeout=5000)
        assert c.data["status"] == "Inserted" and not c.target, c.data["error"]
        assert c.mem.target_platform == "ChatGPT"
        assert (
            deliveries == [(target, c.mem.prompt)] and "offline timer" in c.mem.prompt
        )
        c.action("insert", "")
        assert len(deliveries) == 1
    finally:
        c.shutdown()
