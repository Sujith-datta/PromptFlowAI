import sys
from types import SimpleNamespace
from dataclasses import replace

from app.integrations import macos


def test_hold_repeats_and_releases():
    events = []
    chord = macos.Chord(["ctrl", "alt", "space"], events.append)
    for key in ["ctrl", "alt", "space", "space", "other"]:
        chord.press(key)
    chord.release("other")
    assert events == ["hold"]
    chord.release("ctrl")
    chord.release("alt")
    chord.release("space")
    assert events == ["hold", "release"]


def test_only_original_textedit_caret(monkeypatch):
    writes = []
    target = macos.Target(42, "window", "editor", 4, 8)
    module = SimpleNamespace(
        AXUIElementSetAttributeValue=lambda *args: writes.append(args) or 0
    )
    monkeypatch.setitem(sys.modules, "ApplicationServices", module)
    for key in vars(target):
        monkeypatch.setattr(macos, "focused", lambda: replace(target, **{key: 100}))
        assert not macos.insert(target, "Hello")
    assert not writes
    monkeypatch.setattr(macos, "focused", lambda: target)
    assert macos.insert(target, "Hello")
    assert writes == [("editor", "AXSelectedText", "Hello")]


def test_mac_imports():
    if sys.platform == "darwin":
        import ApplicationServices as ax
        import Quartz
        from AppKit import NSWorkspace
        from pynput.keyboard import HotKey

        assert NSWorkspace and ax.AXUIElementSetAttributeValue
        assert Quartz.CGPreflightListenEventAccess
        assert len(HotKey.parse("<ctrl>+<alt>+<space>")) == 3
