"""Native EDIT fixture, isolated from the interactive desktop and the clipboard."""

import sys, time
import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="Windows edit messages")
def test_undo_unicode_native(monkeypatch):
    import win32gui, win32con
    from app.integrations.windows import desktop

    initial = "Before  after"
    handle = win32gui.CreateWindowEx(
        0, "EDIT", initial, win32con.ES_MULTILINE, 0, 0, 320, 80, 0, 0, 0, None
    )
    try:
        win32gui.SendMessage(handle, win32con.EM_SETSEL, 7, 7)
        assert desktop.selection(handle) == (7, 7)
        # Inject only target discovery. Insertion, verification and undo go through Windows.
        target = (handle, handle, 0, None, None, 7, len(initial))
        monkeypatch.setattr(
            desktop,
            "focused",
            lambda: target if desktop.selection(handle) == (7, 7) else None,
        )
        payload = "हिन्दी\nతెలుగు 🌎"
        started = time.monotonic()
        assert desktop.insert(target, payload)
        print("Native edit ms", (time.monotonic() - started) * 1000)
        assert (
            win32gui.GetWindowText(handle).replace("\r\n", "\n")
            == "Before " + payload + " after"
        )
        assert not desktop.insert(target, payload)
        win32gui.SendMessage(handle, win32con.EM_UNDO, 0, 0)
        assert win32gui.GetWindowText(handle) == initial
    finally:
        win32gui.DestroyWindow(handle)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows hotkey polling")
def test_release_any_modifier(monkeypatch):
    from app.integrations.windows import desktop
    from types import SimpleNamespace

    keys = {17, 18, 32}
    chord = SimpleNamespace(chord=[(17,), (18,), (32,)])
    monkeypatch.setattr(
        desktop.user, "GetAsyncKeyState", lambda key: 0x8000 if key in keys else 0
    )
    assert desktop.Hotkeys.chord_down(chord)
    keys.remove(18)
    assert not desktop.Hotkeys.chord_down(chord)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows edit messages")
def test_truncated_insert_is_not_reported_as_success(monkeypatch):
    import win32gui, win32con
    from app.integrations.windows import desktop

    handle = win32gui.CreateWindowEx(
        0, "EDIT", "", win32con.ES_MULTILINE, 0, 0, 320, 80, 0, 0, 0, None
    )
    try:
        target = (handle, handle, 0, None, None, 0, 0)
        win32gui.SendMessage(handle, win32con.EM_SETLIMITTEXT, 5, 0)
        monkeypatch.setattr(desktop, "focused", lambda: target)
        with pytest.raises(OSError, match="could not be confirmed"):
            desktop.insert(target, "This will not fit.")
        assert win32gui.GetWindowText(handle) == "This "
    finally:
        win32gui.DestroyWindow(handle)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows hotkey registration")
def test_transient_shortcut_conflict(qapp, monkeypatch):
    from app.integrations.windows import desktop

    attempts = []

    def register(_, key, *args):
        attempts.append(key)
        return attempts.count(key) > 1 or key == 1102

    monkeypatch.setattr(desktop.user, "RegisterHotKey", register)
    monkeypatch.setattr(desktop.user, "UnregisterHotKey", lambda *args: True)
    h = desktop.Hotkeys(lambda _: None)
    try:
        assert h.bind(
            {"toggle": ({"ctrl", "alt"}, "space"), "handsKey": ({"ctrl", "alt"}, "d")}
        ) == ["toggle"]
        assert not h.retry()
        assert attempts == [1101, 1102, 1101] and h.keys[1101] == "toggle"
    finally:
        h.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows hotkey dispatch")
def test_tap_and_hold(qtbot, monkeypatch):
    from app.integrations.windows import desktop

    events = []
    h = desktop.Hotkeys(events.append)
    try:
        monkeypatch.setattr(h, "chord_down", lambda: False)
        h.hold()
        qtbot.waitUntil(lambda: not h.held)
        assert events == []
        h.hold()
        assert events == ["handsKey"]
        monkeypatch.setattr(h, "chord_down", lambda: True)
        h.hold()
        qtbot.waitUntil(lambda: len(events) == 2)
        monkeypatch.setattr(h, "chord_down", lambda: False)
        qtbot.waitUntil(lambda: len(events) == 3)
        assert events == ["handsKey", "hold", "release"]
    finally:
        h.close()
