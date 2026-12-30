"""A single foreground-only edit in a verified ChatGPT composer. Never send Enter."""

from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
import ctypes as c
from ctypes import wintypes as w
import os
import time
from urllib.parse import urlsplit

import psutil
import win32clipboard as clipboard
import win32gui
import win32process

user = c.windll.user32
HOSTS = {
    "msedge.exe",
    "chrome.exe",
    "brave.exe",
    "firefox.exe",
    "chatgpt.exe",
    "arc.exe",
    "opera.exe",
    "vivaldi.exe",
}


@dataclass(frozen=True)
class Composer:
    window: int
    pid: int
    started: float
    document: tuple
    field: tuple
    location: int
    content: int
    caret: int
    platform: str = "ChatGPT"


def composer_platform(address, identity, classes, role):
    if trusted_url(address) and identity == "prompt-textarea":
        return "ChatGPT"
    try:
        url = urlsplit(address)
        if (
            url.scheme != "https"
            or url.port not in (None, 443)
            or url.username
            or url.password
        ):
            return None
        if role != "textbox":
            return None
        if url.hostname == "claude.ai" and "ProseMirror" in classes.split():
            return "Claude"
        if url.hostname == "gemini.google.com" and "ql-editor" in classes.split():
            return "Gemini"
    except (ValueError, TypeError):
        pass
    return None


def trusted_url(address):
    try:
        url = urlsplit(address)
        return (
            url.scheme == "https"
            and url.hostname in {"chatgpt.com", "www.chatgpt.com", "chat.openai.com"}
            and not url.username
            and not url.password
            and url.port in (None, 443)
        )
    except (ValueError, TypeError):
        return False


@lru_cache(maxsize=1)
def automation():
    import comtypes.client as client

    u = client.GetModule("UIAutomationCore.dll")
    return u, client.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)


def _normalize(text):
    return text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")


def inspect_field():
    """Only inspect the focused control. Keep hashes, never the conversation or URL."""
    window = win32gui.GetForegroundWindow()
    if not window:
        return None
    pid = win32process.GetWindowThreadProcessId(window)[1]
    if pid == os.getpid():
        return None
    proc = psutil.Process(pid)
    host = proc.name().casefold()
    if host not in HOSTS:
        return None
    u, client = automation()
    el = client.GetFocusedElement()
    if (
        not el
        or not el.CurrentHasKeyboardFocus
        or not el.CurrentIsEnabled
        or el.CurrentIsPassword
        or el.CurrentIsOffscreen
        or el.CurrentControlType != u.UIA_EditControlTypeId
    ):
        return None
    # Never accept a generic textbox, a title match, or a password/readonly field.
    if el.GetCurrentPropertyValue(u.UIA_ValueIsReadOnlyPropertyId):
        return None
    if "readonly=true" in el.CurrentAriaProperties.lower():
        return None
    doc = el
    for _ in range(48):
        doc = client.RawViewWalker.GetParentElement(doc)
        if not doc:
            return None
        if doc.CurrentControlType == u.UIA_DocumentControlTypeId:
            break
    else:
        return None
    address = doc.GetCurrentPropertyValue(
        u.UIA_ValueValuePropertyId
    ) or doc.GetCurrentPropertyValue(u.UIA_LegacyIAccessibleValuePropertyId)
    if not isinstance(address, str):
        return None
    platform = composer_platform(
        address, el.CurrentAutomationId, el.CurrentClassName, el.CurrentAriaRole
    )
    if not platform:
        return None
    # Bind to the browser window even when a WebView provider lives in another process.
    if el.CurrentProcessId != pid:
        if not any(p.pid == pid for p in psutil.Process(el.CurrentProcessId).parents()):
            return None
    obj = el.GetCurrentPattern(u.UIA_TextPatternId)
    if not obj:
        return None
    pattern = obj.QueryInterface(u.IUIAutomationTextPattern)
    selection = pattern.GetSelection()
    if not selection or selection.Length != 1:
        return None
    caret = selection.GetElement(0)
    if caret.CompareEndpoints(0, caret, 1) != 0:
        return None
    field = pattern.DocumentRange
    before = field.Clone()
    before.MoveEndpointByRange(1, caret, 0)
    value = _normalize(field.GetText(-1))
    offset = min(len(value), len(before.GetText(-1).replace("\r\n", "\n")))
    if user.GetForegroundWindow() != window or not el.CurrentHasKeyboardFocus:
        return None
    return (
        Composer(
            window,
            pid,
            proc.create_time(),
            tuple(doc.GetRuntimeId()),
            tuple(el.GetRuntimeId()),
            hash(address),
            hash(value),
            offset,
            platform,
        ),
        value,
    )


def focused():
    try:
        result = inspect_field()
        return result[0] if result else None
    except Exception:
        # Inaccessible providers and tabs closing during inspection fail closed.
        return None


@contextmanager
def _open():
    for n in range(8):
        try:
            clipboard.OpenClipboard(None)
            break
        except Exception:
            if n == 7:
                raise
            time.sleep(0.012)
    try:
        yield
    finally:
        clipboard.CloseClipboard()


def _snapshot():
    ids = []
    fmt = 0
    while fmt := clipboard.EnumClipboardFormats(fmt):
        ids.append(fmt)
    saved = []
    size = 0
    for fmt in ids:
        if fmt == clipboard.CF_BITMAP and clipboard.CF_DIB in ids:
            continue  # Windows synthesizes the bitmap from the DIB.
        if fmt < 0xC000 and fmt not in (1, 7, 8, 13, 15, 16, 17):
            raise ValueError("Clipboard contains a non-copyable format.")
        data = clipboard.GetGlobalMemory(clipboard.GetClipboardDataHandle(fmt))
        size += len(data)
        if size > 32 * 1024 * 1024 or not data:
            raise ValueError("Cannot safely preserve the clipboard.")
        saved.append((fmt, data))
    return saved


def _restore(saved):
    clipboard.EmptyClipboard()
    for fmt, data in saved:
        # Pass a real HGLOBAL to avoid the extra NUL added by pywin32's byte conversion.
        k = c.windll.kernel32
        k.GlobalAlloc.restype = k.GlobalLock.restype = c.c_void_p
        handle = c.c_void_p(k.GlobalAlloc(0x42, c.c_size_t(len(data))))
        if not handle:
            raise MemoryError("Clipboard allocation failed.")
        try:
            ptr = k.GlobalLock(handle)
            if not ptr:
                raise OSError("Cannot lock clipboard data.")
            try:
                c.memmove(ptr, data, len(data))
            finally:
                k.GlobalUnlock(handle)
            if not user.SetClipboardData(fmt, handle):
                raise OSError("Clipboard restore failed.")
        except Exception:
            k.GlobalFree(handle)
            raise


@contextmanager
def temporary_text(text):
    """Preserve transferable clipboard formats. Respect any intervening copy."""
    exclude = clipboard.RegisterClipboardFormat(
        "ExcludeClipboardContentFromMonitorProcessing"
    )
    marker = os.urandom(16)
    with _open():
        saved = _snapshot()
        clipboard.EmptyClipboard()
        try:
            clipboard.SetClipboardData(exclude, marker)
            clipboard.SetClipboardText(
                text.replace("\n", "\r\n"), clipboard.CF_UNICODETEXT
            )
        except Exception:
            _restore(saved)
            raise
    # Closing the clipboard creates implicit text formats and changes its sequence.
    with _open():
        if not clipboard.IsClipboardFormatAvailable(
            exclude
        ) or not clipboard.GetGlobalMemory(
            clipboard.GetClipboardDataHandle(exclude)
        ).startswith(marker):
            raise ValueError("Clipboard changed. Draft kept in PromptFlow.")
        sequence = clipboard.GetClipboardSequenceNumber()

    def unchanged():
        return clipboard.GetClipboardSequenceNumber() == sequence

    try:
        yield unchanged
    finally:
        with _open():
            if unchanged() and clipboard.IsClipboardFormatAvailable(exclude):
                _restore(saved)


class _Input(c.Structure):
    class _Key(c.Structure):
        _fields_ = [
            ("key", w.WORD),
            ("scan", w.WORD),
            ("flags", w.DWORD),
            ("time", w.DWORD),
            ("extra", c.c_size_t),
        ]

    class _Mouse(c.Structure):
        _fields_ = [
            ("x", w.LONG),
            ("y", w.LONG),
            ("data", w.DWORD),
            ("flags", w.DWORD),
            ("time", w.DWORD),
            ("extra", c.c_size_t),
        ]

    _fields_ = [
        ("kind", w.DWORD),
        ("key", _Key),
        ("pad", c.c_byte * (c.sizeof(_Mouse) - c.sizeof(_Key))),
    ]


def paste_once():
    events = (_Input * 4)()
    for event, (key, flags) in zip(events, [(17, 0), (86, 0), (86, 2), (17, 2)]):
        event.kind = 1
        event.key.key = key
        event.key.flags = flags
    if user.SendInput(4, events, c.sizeof(_Input)) != 4:
        raise OSError("Paste could not be confirmed. Check ChatGPT before copying.")


def insert(target, text):
    if not isinstance(target, Composer) or not text.strip() or "\x00" in text:
        return False
    if any(user.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
        return False
    result = inspect_field()
    if not result or result[0] != target:
        return False
    original = result[1]
    payload = _normalize(text)
    expected = original[: target.caret] + payload + original[target.caret :]
    with temporary_text(payload) as unchanged:
        if (
            focused() != target
            or not unchanged()
            or win32gui.GetForegroundWindow() != target.window
        ):
            return False
        if any(user.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
            return False
        paste_once()
        for _ in range(20):
            time.sleep(0.04)
            if not unchanged():
                break
            current = inspect_field()
            if not current:
                break
            after, value = current
            if (after.window, after.document, after.field, after.location) != (
                target.window,
                target.document,
                target.field,
                target.location,
            ):
                break
            if value == expected:
                return True
    raise OSError("Check the draft before copying. The edit could not be verified.")
