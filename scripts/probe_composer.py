"""Exercise the Windows accessibility target in an isolated, offline scratch window."""

import time
from pathlib import Path
import win32gui, win32process
import comtypes.client as cc
import psutil
from unittest.mock import patch
from app.integrations.windows import chatgpt

u = cc.GetModule("UIAutomationCore.dll")
a = cc.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)


def test():
    candidates = []

    def own_window(hwnd, extra):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd).startswith(
            "PromptFlow scratch composer"
        ):
            proc = psutil.Process(win32process.GetWindowThreadProcessId(hwnd)[1])
            if any("pf-qa-edge" in v for v in proc.cmdline()):
                candidates.append(hwnd)

    for attempt in range(80):
        time.sleep(0.15)
        if attempt in (5, 20):
            win32gui.EnumWindows(own_window, None)
            if candidates:
                own = candidates[-1]
                try:
                    win32gui.ShowWindow(own, 9)
                    win32gui.SetForegroundWindow(own)
                except Exception as exc:
                    print(type(exc).__name__)
                root = a.ElementFromHandle(own)
                edit = root.FindFirst(
                    u.TreeScope_Descendants,
                    a.CreatePropertyCondition(
                        u.UIA_AutomationIdPropertyId, "prompt-textarea"
                    ),
                )
                if edit:
                    edit.SetFocus()
                print(
                    "Found field",
                    bool(edit),
                    "focused window",
                    own == win32gui.GetForegroundWindow(),
                )
        w = win32gui.GetForegroundWindow()
        if not win32gui.GetWindowText(w).startswith("PromptFlow scratch composer"):
            continue
        p = psutil.Process(win32process.GetWindowThreadProcessId(w)[1])
        if not any("pf-qa-edge" in v for v in p.cmdline()):
            continue
        el = a.GetFocusedElement()
        if not el or el.CurrentControlType != u.UIA_EditControlTypeId:
            continue
        break
    else:
        for hwnd in set(candidates):
            if win32gui.GetWindowText(hwnd).startswith("PromptFlow scratch composer"):
                win32gui.PostMessage(hwnd, 0x10, 0, 0)
        raise RuntimeError(
            f"Scratch field did not get focus. Windows: {len(set(candidates))}"
        )
    try:
        print(
            "Field",
            el.CurrentAutomationId,
            el.CurrentClassName,
            el.CurrentName,
            el.CurrentAriaRole,
            el.CurrentAriaProperties,
            el.GetRuntimeId(),
        )
        cur = el
        for i in range(32):
            if not cur:
                break
            if cur.CurrentControlType == u.UIA_DocumentControlTypeId:
                print(
                    "Document URL exposed",
                    cur.GetCurrentPropertyValue(u.UIA_ValueValuePropertyId),
                    cur.GetCurrentPropertyValue(u.UIA_LegacyIAccessibleValuePropertyId),
                )
                break
            cur = a.RawViewWalker.GetParentElement(cur)
        pattern = el.GetCurrentPattern(u.UIA_TextPatternId)
        if pattern:
            txt = pattern.QueryInterface(u.IUIAutomationTextPattern)
            print(
                "Selection",
                txt.GetSelection().Length,
                "contents",
                repr(txt.DocumentRange.GetText(-1)),
            )
        local = Path("scripts/composer_fixture.html").resolve().as_uri()
        with patch.object(chatgpt, "trusted_url", lambda url: url == local):
            target = chatgpt.focused()
            assert target and target.window == w, "Could not verify the scratch input"
            with chatgpt._open():
                saved = chatgpt._snapshot()
            text = "Create a weekly study plan.\nInclude Maths and Science."
            print("Insert", chatgpt.insert(target, text))
            time.sleep(0.25)
            print(
                "Received",
                repr(txt.DocumentRange.GetText(-1)),
                win32gui.GetWindowText(w),
            )
            assert " / 1 / " in win32gui.GetWindowText(w)
            assert not chatgpt.insert(target, text)
            with chatgpt._open():
                snapshot = chatgpt._snapshot()
                print(
                    "Format sizes before and after",
                    [(k, len(v)) for k, v in saved],
                    [(k, len(v)) for k, v in snapshot],
                )
                assert all(item in snapshot for item in saved)
            print("Paste registered once, original clipboard formats preserved")
    finally:
        if win32gui.GetWindowText(w).startswith("PromptFlow scratch composer"):
            win32gui.PostMessage(w, 0x10, 0, 0)
        for hwnd in set(candidates) - {w}:
            if win32gui.GetWindowText(hwnd).startswith("PromptFlow scratch composer"):
                win32gui.PostMessage(hwnd, 0x10, 0, 0)


if __name__ == "__main__":
    test()
