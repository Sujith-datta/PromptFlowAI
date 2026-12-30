from threading import Event
from types import SimpleNamespace
import numpy as np
import sounddevice as sd
import pytest
from app.audio import capture
from app.core.config import Settings
from app.ai.conversation.interview import Memory
from app.core.controller import Controller


@pytest.fixture(autouse=True)
def input_endpoint(monkeypatch):
    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda *args: dict(default_samplerate=16000, max_input_channels=1),
    )


def test_hold_release_drains_queued_audio(monkeypatch):
    finish = Event()

    class Detector:
        voiced = 20
        quiet = 0

        def feed(self, frame):
            return True

    class Stream:
        active = True

        def __init__(self, **args):
            self.callback = args["callback"]

        def __enter__(self):
            def push():
                self.callback(
                    np.ones((512, 1), np.float32),
                    512,
                    None,
                    SimpleNamespace(input_overflow=False),
                )

            push()
            push()
            finish.set()
            with pytest.raises(sd.CallbackStop):
                push()
            self.active = False
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(sd, "InputStream", Stream)
    monkeypatch.setattr(capture, "devices", lambda: {})
    monkeypatch.setattr(capture, "Detector", Detector)
    audio = capture.capture(Settings(), Event(), finish, lambda x: None, manual=True)
    assert audio.shape == (1024,)


def test_denied_microphone(monkeypatch):
    def denied(**kwargs):
        raise PermissionError("access denied")

    monkeypatch.setattr(sd, "InputStream", denied)
    monkeypatch.setattr(capture, "devices", lambda: {})
    signals = []
    with pytest.raises(PermissionError):
        capture.capture(
            Settings(),
            Event(),
            Event(),
            lambda x: None,
            test=True,
            opened=lambda: signals.append("listening"),
        )
    assert not signals


def test_hands_free_requires_spoken_origin(tmp_path, qtbot, monkeypatch):
    c = Controller(tmp_path, True)
    try:
        c.cfg.handsfree = True
        c.cfg.speak = False
        calls = []
        monkeypatch.setattr(c, "record", lambda: calls.append("mic"))
        c.handle("done", Memory(question="Who is the audience?"))
        assert calls == []
        c.spoken_turn = True
        c.handle("done", Memory(question="How long?"))
        assert calls == ["mic"]
        c.cancel()
        assert not c.spoken_turn
    finally:
        c.shutdown()


def test_dictation_and_followup(tmp_path, qtbot, monkeypatch):
    from app.integrations import desktop

    c = Controller(tmp_path, True)
    try:
        inserted = []
        monkeypatch.setattr(
            desktop, "insert", lambda target, value: inserted.append(value) or True
        )
        c.cfg.insertion = c.cfg.autoInsert = True
        c.cfg.speak = False
        c.target = (10, 20)
        c.voice_session = True
        c.held = True
        c.handle("done", Memory(question="Which industry?"))
        assert not inserted
        c.cfg.inputMode = "Dictation"
        c.handle("done", ("speech", "A clinic."))
        c.action("insert", "")
        assert inserted == ["A clinic."]
        assert c.mem.prompt == "A clinic."
    finally:
        c.shutdown()
