"""Offline integration check. Never opens a mic or touches another application's content."""

import sys, time, tempfile, contextlib
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from app.core.controller import Controller
from app.services.models import Models
from app.core.config import ROOT
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
import psutil


def check():
    app = QApplication([])
    if sys.platform == "win32":
        from PySide6.QtGui import QFontDatabase
        import os

        for name in ("segoeui", "segoeuib", "seguisb"):
            QFontDatabase.addApplicationFont(
                str(Path(os.environ["WINDIR"]) / "Fonts" / (name + ".ttf"))
            )
    QQuickStyle.setStyle("Basic")
    with tempfile.TemporaryDirectory() as temp, contextlib.ExitStack() as cleanup:
        bridge = Controller(Path(temp), True)
        cleanup.callback(bridge.shutdown)
        engine = QQmlApplicationEngine()
        engine.warnings.connect(
            lambda warnings: print([w.toString() for w in warnings])
        )
        engine.rootContext().setContextProperty("api", bridge)
        engine.rootContext().setContextProperty("hasTray", False)
        bridge.setting("model", "Lite")
        bridge.setting("speak", False)
        bridge.setting("platform", "OpenAI Codex")
        bridge.setting("onboarded", True)
        real = Models(Path(sys.argv[1]))
        bridge.llm.models = bridge.stt.models = bridge.embed.models = real
        engine.load(str(ROOT / "app/ui/Main.qml"))
        win = engine.rootObjects()[0]
        win.resize(1140, 796)
        print("Window mounted", flush=True)
        t = time.monotonic()
        peak = 0
        for mode, text in [
            ("turn", "I want to build an AI receptionist."),
            (
                "generate",
                "Dental clinic, Python, phone and chat, scheduling and cancellations. Include tests.",
            ),
        ]:
            bridge.action(mode, text)
            print(mode, bridge.busy, flush=True)
            while bridge.busy:
                app.processEvents()
                time.sleep(0.03)
                peak = max(peak, psutil.Process().memory_info().rss)
                assert time.monotonic() - t < 300
            assert not bridge.data["error"], bridge.data["error"]
            print(mode, bridge.data["status"], bridge.data["metrics"], flush=True)
            QTest.qWait(150)
            win.grabWindow().save(".build/" + mode + ".png")
        assert bridge.mem.prompt and bridge.history.list()
        print("rss peak MiB", peak / 2**20, "time", time.monotonic() - t)
        del engine


if __name__ == "__main__":
    check()
