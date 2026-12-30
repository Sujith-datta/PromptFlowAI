import ctypes, os, re, time
from ctypes import wintypes
from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication

user = ctypes.windll.user32


class Hotkeys(QAbstractNativeEventFilter):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.keys = {}
        self.held = False
        self.last_tap = 0
        self.pending = {}
        QCoreApplication.instance().installNativeEventFilter(self)

    def escape(self, enabled):
        if enabled and 1199 not in self.keys:
            if user.RegisterHotKey(None, 1199, 0x4000, 27):
                self.keys[1199] = "cancel"
        if not enabled and 1199 in self.keys:
            user.UnregisterHotKey(None, 1199)
            del self.keys[1199]

    def hold(self):
        from PySide6.QtCore import QTimer

        if self.held:
            return
        now = time.monotonic()
        if self.last_tap and now - self.last_tap <= 0.5:
            self.last_tap = 0
            self.callback("handsKey")
            return
        self.held = True
        started = False

        def poll():
            nonlocal started
            if not self.held:
                return
            if self.chord_down():
                if not started:
                    self.callback("hold")
                    started = True
                QTimer.singleShot(20, poll)
            else:
                self.held = False
                if started:
                    self.callback("release")
                else:
                    self.last_tap = now

        QTimer.singleShot(160, poll)

    def chord_down(self):
        return all(
            any(user.GetAsyncKeyState(key) & 0x8000 for key in group)
            for group in self.chord
        )

    def close(self):
        self.held = False
        for n in self.keys:
            user.UnregisterHotKey(None, n)
        self.keys.clear()
        self.pending.clear()
        self.last_tap = 0

    def bind(self, keys):
        self.close()
        for n, (name, (mods, key)) in enumerate(keys.items(), 1101):
            flags = 0x4000 + sum(
                {"alt": 1, "ctrl": 2, "shift": 4, "cmd": 8}[m] for m in mods
            )
            code = {"enter": 13, "space": 32}.get(key, ord(key[0].upper()))
            if name == "toggle":
                modifier_keys = {
                    "alt": (18,),
                    "shift": (16,),
                    "ctrl": (17,),
                    "cmd": (91, 92),
                }
                self.chord = [(code,), *(modifier_keys[m] for m in mods)]
            self.pending[n] = (name, flags, code)
        return self.retry()

    def retry(self):
        for n, (name, flags, code) in list(self.pending.items()):
            if user.RegisterHotKey(None, n, flags, code):
                self.keys[n] = name
                del self.pending[n]
        return [name for name, _, _ in self.pending.values()]

    def nativeEventFilter(self, kind, msg):
        if kind in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            event = wintypes.MSG.from_address(int(msg))
            if event.message == 0x312 and event.wParam in self.keys:
                if self.keys[event.wParam] == "toggle":
                    self.hold()
                else:
                    self.callback(self.keys[event.wParam])
                return True, 0
        return False, 0


def selection(child):
    start, end = wintypes.DWORD(), wintypes.DWORD()
    result = ctypes.c_size_t()
    if not user.SendMessageTimeoutW(
        wintypes.HWND(child),
        0xB0,
        ctypes.byref(start),
        ctypes.byref(end),
        2,
        250,
        ctypes.byref(result),
    ):
        raise OSError("Unresponsive control")
    return start.value, end.value


def focused():
    import win32gui, win32process, psutil

    window = win32gui.GetForegroundWindow()
    if not window:
        return
    thread, pid = win32process.GetWindowThreadProcessId(window)
    if pid == os.getpid():
        return
    proc = psutil.Process(pid)
    if proc.name().casefold() not in ("notepad.exe", "wordpad.exe"):
        return

    class Info(ctypes.Structure):
        _fields_ = (
            [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD)]
            + [
                (name, wintypes.HWND)
                for name in ("active", "focus", "capture", "menu", "move", "caret")
            ]
            + [("rect", wintypes.RECT)]
        )

    info = Info()
    info.cbSize = ctypes.sizeof(info)
    if not user.GetGUIThreadInfo(thread, ctypes.byref(info)) or not info.focus:
        return
    child = info.focus
    klass = win32gui.GetClassName(child).casefold()
    style = win32gui.GetWindowLong(child, -16)
    if (
        klass not in ("edit", "richeditd2dpt", "richedit50w", "richedit20w")
        or not style & 4
        or style & (0x20 | 0x800)
    ):
        return
    if not win32gui.IsWindowEnabled(child) or not win32gui.IsWindowVisible(child):
        return
    if user.SendMessageW(wintypes.HWND(child), 0xD2, 0, 0):
        return
    title = win32gui.GetWindowText(window)
    if re.search(
        "password|secret|token|credential|private key|payment|bank", title, re.I
    ):
        return
    start, end = selection(child)
    if start != end:
        return
    return (
        window,
        child,
        pid,
        proc.create_time(),
        hash(title),
        start,
        win32gui.GetWindowTextLength(child),
    )


def insert(target, text):
    from app.integrations.windows import chatgpt

    if isinstance(target, chatgpt.Composer):
        return chatgpt.insert(target, text)
    if not target or not text.strip() or "\x00" in text:
        return False
    if focused() != target:
        return False
    child = target[1]
    if any(user.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
        return False
    # Directly address the verified editor. No key simulation and no clipboard.
    result = ctypes.c_size_t()
    payload = text.replace("\r\n", "\n").replace("\n", "\r\n")
    import win32gui

    # Classic EDIT counts both halves of CRLF. RichEdit counts paragraph marks.
    expected = (
        payload.replace("\r\n", "\r")
        if win32gui.GetClassName(child).lower().startswith("richedit")
        else payload
    )
    expected_end = target[5] + len(expected.encode("utf-16-le")) // 2
    if focused() != target:
        return False
    ok = user.SendMessageTimeoutW(
        wintypes.HWND(child),
        0xC2,
        1,
        ctypes.c_wchar_p(payload),
        2,
        1200,
        ctypes.byref(result),
    )
    if not ok:
        raise OSError("Check the editor before pasting. Insertion was not confirmed.")
    start, end = selection(child)
    if start != end or start != expected_end:
        raise OSError("Check your editor. The result could not be confirmed.")
    return True
