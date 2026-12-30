import os, sys, tempfile, time
from pathlib import Path
from app.core.config import ROOT, data_path
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtCore import QTimer, QLockFile
from PySide6.QtGui import QIcon
from PySide6.QtQuickControls2 import QQuickStyle
from app.core.controller import Controller


def main():
    start = time.perf_counter()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    if os.name != "nt":
        os.umask(0o077)
    if "--verify-runtime" in sys.argv:
        from app.services.diagnose import test_runtime

        return test_runtime()
    app = QApplication(sys.argv)
    app.setApplicationName("PromptFlow AI")
    app.setApplicationVersion("0.1.5")
    app.setWindowIcon(QIcon(str(ROOT / "assets/logo/mark.svg")))
    QQuickStyle.setStyle("Basic")
    smoke = "--smoke" in sys.argv
    if smoke and os.name == "nt":
        from PySide6.QtGui import QFontDatabase

        for name in ("segoeui", "segoeuib", "seguisb"):
            QFontDatabase.addApplicationFont(
                str(Path(os.environ["WINDIR"]) / "Fonts" / (name + ".ttf"))
            )
    tmp = tempfile.TemporaryDirectory() if smoke else None
    folder = Path(tmp.name) if tmp else data_path()
    lock = QLockFile(str(folder / "app.lock"))
    if not lock.tryLock(50):
        return 2
    bridge = Controller(folder, smoke)
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("api", bridge)
    tray = QSystemTrayIcon(app.windowIcon(), app)
    has_tray = tray.isSystemTrayAvailable() and not smoke
    engine.rootContext().setContextProperty("hasTray", has_tray)
    if smoke:
        engine.warnings.connect(
            lambda errors: print([error.toString() for error in errors])
        )
    engine.load(str(ROOT / "app/ui/Main.qml"))
    if not engine.rootObjects():
        bridge.shutdown()
        return 1
    window = engine.rootObjects()[0]
    if smoke:
        window.resize(1140, 796)
    if has_tray:
        app.setQuitOnLastWindowClosed(False)
        menu = QMenu()
        menu.addAction("Dashboard", lambda: bridge.navigate.emit(0))
        menu.addAction("Floating assistant", lambda: bridge.action("toggle", ""))
        menu.addAction("Cancel", bridge.cancel)
        menu.addSeparator()
        menu.addAction("Quit PromptFlow AI", app.quit)
        tray.setContextMenu(menu)
        tray.setToolTip("PromptFlow AI")
        tray.activated.connect(
            lambda why: bridge.navigate.emit(0)
            if why == QSystemTrayIcon.ActivationReason.Trigger
            else None
        )
        tray.show()
        if "--tray" in sys.argv and bridge.cfg.onboarded:
            window.hide()
    app.aboutToQuit.connect(bridge.shutdown)
    if smoke:
        import psutil

        def report():
            print(
                "startup",
                time.perf_counter() - start,
                "rss MiB",
                psutil.Process().memory_info().rss / 2**20,
            )
            if "--screens" in sys.argv:
                from PySide6.QtTest import QTest

                Path(".build").mkdir(exist_ok=True)
                bridge.setting("reduced", True)

                def snap(name):
                    QTest.qWait(110)
                    window.grabWindow().save(f".build/{name}.png")

                snap("welcome")
                for i in range(1, 10):
                    window.setProperty("step", i)
                    snap(f"setup{i}")
                bridge.panel.emit("show")
                QTest.qWait(100)
                for w in app.topLevelWindows():
                    if w.objectName() == "voiceBall":
                        w.grabWindow().save(".build/ball.png")
                        w.setProperty("expanded", True)
                        QTest.qWait(100)
                        for other in app.topLevelWindows():
                            if other != window and other != w and other.isVisible():
                                other.grabWindow().save(".build/caption.png")
                bridge.panel.emit("toggle")
                bridge.setting("onboarded", True)
                for theme in ("Dark", "Light"):
                    bridge.setting("theme", theme)
                    for page in range(7):
                        bridge.navigate.emit(page)
                        QTest.qWait(250)
                        snap(f"{theme}{page}")
                bridge.navigate.emit(0)
                window.resize(888, 636)
                snap("compact")
                app.quit()
            else:
                app.quit()

        QTimer.singleShot(200, report)
    result = app.exec()
    tray.hide()
    lock.unlock()
    del engine
    return result


if __name__ == "__main__":
    sys.exit(main())
