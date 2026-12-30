"""Mac voice shortcuts and narrowly scoped, clipboard-free TextEdit insertion."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    pid: int
    window: object
    editor: object
    caret: int
    length: int


def focused():
    try:
        from AppKit import NSWorkspace
        import ApplicationServices as ax

        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        if (
            app.bundleIdentifier() != "com.apple.TextEdit"
            or not ax.AXIsProcessTrusted()
        ):
            return None
        pid = app.processIdentifier()
        root = ax.AXUIElementCreateApplication(pid)

        def get(element, key):
            err, value = ax.AXUIElementCopyAttributeValue(element, key, None)
            if err or value is None:
                raise ValueError(key)
            return value

        window = get(root, "AXFocusedWindow")
        editor = get(root, "AXFocusedUIElement")
        if (
            get(editor, "AXRole") != "AXTextArea"
            or get(editor, "AXWindow") != window
            or not get(editor, "AXFocused")
            or not get(editor, "AXEnabled")
        ):
            return None
        err, writable = ax.AXUIElementIsAttributeSettable(
            editor, "AXSelectedText", None
        )
        if err or not writable:
            return None
        ok, span = ax.AXValueGetValue(
            get(editor, "AXSelectedTextRange"), ax.kAXValueCFRangeType, None
        )
        if not ok or span.length or span.location < 0:
            return None
        return Target(
            pid, window, editor, span.location, get(editor, "AXNumberOfCharacters")
        )
    except Exception:
        return None


def insert(target, text):
    if not isinstance(target, Target) or not text or focused() != target:
        return False
    try:
        import ApplicationServices as ax

        return (
            ax.AXUIElementSetAttributeValue(target.editor, "AXSelectedText", text) == 0
        )
    except Exception:
        return False


class Chord:
    """Only track the configured talk keys. Ignore repeat and finish on first release."""

    def __init__(self, keys, callback):
        self.keys = frozenset(keys)
        self.down = set()
        self.callback = callback

    def press(self, key):
        if key in self.keys and key not in self.down:
            self.down.add(key)
            if self.down == self.keys:
                self.callback("hold")

    def release(self, key):
        active = self.down == self.keys
        if key in self.down:
            self.down.remove(key)
            if active:
                self.callback("release")


class Hotkeys:
    listener = None

    def __init__(self, callback):
        self.callback = callback

    def close(self):
        if self.listener:
            self.listener.stop()
            self.listener = None

    def bind(self, keys):
        self.close()
        from pynput.keyboard import Listener, HotKey
        import Quartz

        if not Quartz.CGPreflightListenEventAccess():
            Quartz.CGRequestListenEventAccess()
            if not Quartz.CGPreflightListenEventAccess():
                return list(keys)
        bindings = []
        for action, (mods, key) in keys.items():
            sequence = [f"<{mod}>" for mod in mods]
            sequence.append(key if len(key) == 1 else f"<{key}>")
            parsed = HotKey.parse("+".join(sequence))
            if action == "toggle":
                bindings.append(Chord(parsed, self.callback))
            else:
                bindings.append(HotKey(parsed, lambda k=action: self.callback(k)))

        def dispatch(event, key, *args):
            if self.listener is listener:
                canonical = listener.canonical(key)
                for binding in bindings:
                    getattr(binding, event)(canonical)

        listener = Listener(
            on_press=lambda k, *a: dispatch("press", k),
            on_release=lambda k, *a: dispatch("release", k),
        )
        self.listener = listener
        listener.start()
        return []
