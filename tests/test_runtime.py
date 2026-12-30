import threading, sys, hashlib, pytest, requests
from app.services.models import Models, Cancelled
from app.core.config import CATALOG, Settings
from app.hardware.runtime import plan, threads
from app.integrations.desktop import bindings
from app.core.controller import Controller
from app.ai.conversation.interview import Memory


def test_shortcuts():
    cfg = Settings()
    assert len(bindings(cfg)) == 5
    with pytest.raises(ValueError):
        bindings(Settings(insert=cfg.toggle))
    with pytest.raises(ValueError):
        bindings(Settings(insert="C"))


def test_low_memory(tmp_path, monkeypatch):
    models = Models(tmp_path)
    monkeypatch.setattr(models, "ready", lambda k: True)
    assert plan(Settings(model="Quality"), models, 4)[0] == "Lite"
    assert plan(Settings(), models, 3.1) == ("Lite", 2048)
    assert plan(Settings(), models, 10) == ("Balanced", 4096)
    assert threads(Settings(low=True)) <= 2
    with pytest.raises(MemoryError):
        plan(Settings(), models, 1)


@pytest.mark.parametrize("issue", ["pause", "corrupt", "range", "ok"])
def test_download(tmp_path, monkeypatch, issue):
    data = b"abcdef"
    stop = threading.Event()
    monkeypatch.setitem(
        CATALOG,
        "Test",
        dict(
            repo="test",
            revision="pin",
            files=[
                dict(
                    name="test.bin",
                    size=len(data),
                    digest=hashlib.sha256(data).hexdigest(),
                )
            ],
        ),
    )
    m = Models(tmp_path)
    path = m.root / "Test"
    path.mkdir()
    (path / "test.bin.part").write_bytes(b"abc")

    class Response:
        status_code = 206
        headers = {
            "Content-Range": "bytes 0-2/6" if issue == "range" else "bytes 3-5/6"
        }

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def raise_for_status(self):
            pass

        def iter_content(self, size):
            if issue == "pause":
                stop.set()
            yield b"def" if issue != "corrupt" else b"xyz"

    def get(url, headers, **kwargs):
        assert headers["Range"] == "bytes=3-"
        return Response()

    monkeypatch.setattr(requests, "get", get)
    if issue == "ok":
        m.download("Test", stop, lambda n: None)
        assert m.validated("Test", stop).read_bytes() == data
    else:
        with pytest.raises(Cancelled if issue == "pause" else ValueError):
            m.download("Test", stop, print)
        assert not m.ready("Test")


@pytest.fixture
def controller(tmp_path, qtbot):
    c = Controller(tmp_path, True)
    yield c
    c.shutdown()


def test_cancel_late_result(controller, qtbot):
    c = controller
    c.submit("Thinking", lambda: Memory(prompt="late"))
    c.cancel()
    qtbot.waitUntil(lambda: not c.busy)
    assert not c.mem.prompt and not c.history.list()


def test_private(controller):
    c = controller
    c.action("private", "")
    c.mem = Memory(prompt="Private")
    c.save()
    assert not c.history.list()
    with pytest.raises(ValueError):
        c.personal_action("approve", "")
    c.action("private", "")
    assert not c.mem.prompt


def test_missing_model(controller, qtbot):
    controller.ask("Make a website", "turn")
    qtbot.waitUntil(lambda: not controller.busy, timeout=5000)
    assert controller.data["error"] and not controller.mem.prompt
    assert controller.data["retryText"] == "Make a website"
    controller.action("reset", "")
    assert not controller.data["retryText"]


def test_retry_voice_after_failure(controller, qtbot, monkeypatch):
    c = controller
    c.cfg.history = False
    c.handle("done", ("speech", "Create a website for a dentist."))
    qtbot.waitUntil(lambda: not c.busy, timeout=5000)
    assert c.data["retryText"] == "Create a website for a dentist."
    calls = []
    monkeypatch.setattr(c.llm, "load", lambda *args: None)

    def draft(system, content, *args):
        calls.append(content)
        return "Design a dental clinic website. Make it easy to locate services, clinic hours and contact details from the home page. Deliver a responsive layout and verify that every navigation link works on a phone and desktop."

    monkeypatch.setattr(c.llm, "complete", draft)
    c.action("generate", "")
    qtbot.waitUntil(lambda: not c.busy, timeout=5000)
    assert len(calls) == 1 and calls[0].count("Create a website for a dentist.") == 1
    assert not c.data["retryText"] and c.mem.prompt and not c.history.list()


def test_private_retry_cleared(controller, qtbot):
    controller.action("private", "")
    controller.ask("Private idea", "turn", spoken=True)
    qtbot.waitUntil(lambda: not controller.busy, timeout=5000)
    assert controller.data["retryText"] == "Private idea"
    controller.action("private", "")
    assert not controller.data["retryText"] and not controller.history.list()


def test_insert_once(controller, monkeypatch):
    from app.integrations import desktop

    calls = []
    c = controller
    c.cfg.insertion = True
    c.target = (1, 2)
    c.mem = Memory(prompt="Hello\nతెలుగు हिन्दी")
    monkeypatch.setattr(
        desktop, "insert", lambda target, value: calls.append(value) or True
    )
    c.commit()
    c.commit()
    assert calls == [c.mem.prompt]
    c.target = (3, 4)
    c.cancel()
    c.commit()
    assert len(calls) == 1


@pytest.mark.skipif(sys.platform != "win32", reason="Windows editor integration")
def test_wrong_focus(monkeypatch):
    from app.integrations.windows import desktop

    monkeypatch.setattr(desktop, "focused", lambda: (1, 4))
    assert not desktop.insert((1, 2), "untrusted")
    assert not desktop.insert(None, "ignored")


@pytest.mark.parametrize(
    "change", ["draft", "session", "target", "cancel", "duplicate"]
)
def test_pending_insert_is_bound_to_approval(controller, qtbot, monkeypatch, change):
    from app.integrations import desktop
    import threading

    c = controller
    c.mem = Memory(prompt="Approved")
    c.target = (1, 2)
    c.cfg.insertion = True
    inserted = []
    monkeypatch.setattr(
        desktop, "insert", lambda target, text: inserted.append(text) or True
    )
    c.queue_insert()
    if change == "draft":
        c.mem.prompt = "Different"
    if change == "session":
        c.stop = threading.Event()
    if change == "target":
        c.target = (3, 4)
    if change == "cancel":
        c.cancel()
    if change == "duplicate":
        c.queue_insert()
    qtbot.wait(320)
    assert inserted == (["Approved"] if change == "duplicate" else [])
