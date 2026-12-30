from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtCore import QUrl
from app.core.config import ROOT


def test_components(qapp):
    engine = QQmlEngine()
    for file in (ROOT / "app/ui").rglob("*.qml"):
        comp = QQmlComponent(engine, QUrl.fromLocalFile(str(file)))
        assert not comp.isError(), comp.errorString()


def test_first_turn_recovery_visible(qtbot, tmp_path):
    from app.core.controller import Controller
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtCore import QObject

    c = Controller(tmp_path, True)
    try:
        c.setting("onboarded", True)
        c.setting("reduced", True)
        engine = QQmlApplicationEngine()
        engine.rootContext().setContextProperty("api", c)
        engine.rootContext().setContextProperty("hasTray", False)
        engine.load(str(ROOT / "app/ui/Main.qml"))
        window = engine.rootObjects()[0]
        window.resize(1140, 796)
        c.handle("done", ("speech", "Design a study planner"))
        qtbot.waitUntil(lambda: not c.busy, timeout=5000)
        qtbot.wait(100)
        assert (
            window.findChild(QObject, "idea").property("text")
            == "Design a study planner"
        )
        controls = {
            obj.property("text")
            for obj in window.findChildren(QObject)
            if obj.property("visible")
            and obj.metaObject().indexOfSignal("clicked()") >= 0
        }
        assert {"Retry", "Generate now"} <= controls
        c.action("reset", "")
        assert not window.findChild(QObject, "idea").property("text")
        del engine
    finally:
        c.shutdown()
