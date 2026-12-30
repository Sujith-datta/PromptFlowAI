import os, sys, subprocess, plistlib, shlex
from pathlib import Path
from app.core.config import ROOT


def shortcut(value):
    parts = value.casefold().replace(" ", "").split("+")
    mods = set(parts[:-1])
    key = parts[-1]
    if (
        not mods
        or not mods <= {"ctrl", "alt", "shift", "cmd"}
        or not (
            key in ("space", "enter")
            or len(key) == 1
            and key.isascii()
            and key.isalnum()
        )
    ):
        raise ValueError(
            "Use Ctrl, Alt, Shift or Cmd plus Space, Enter, a letter or digit."
        )
    return frozenset(mods), key


def bindings(cfg):
    keys = {
        k: shortcut(getattr(cfg, k))
        for k in ("toggle", "generate", "copyKey", "insert", "handsKey")
    }
    if len(set(keys.values())) != len(keys):
        raise ValueError("Duplicate keyboard shortcut")
    return keys


if os.name == "nt":
    from app.integrations.windows.desktop import Hotkeys, focused, insert
    from app.integrations.windows import chatgpt

    def chatgpt_target():
        return chatgpt.focused()

    def is_chatgpt(target):
        return isinstance(target, chatgpt.Composer)
elif sys.platform == "darwin":
    from app.integrations.macos import Hotkeys, focused, insert

    def chatgpt_target():
        return None

    def is_chatgpt(target):
        return False

else:

    def chatgpt_target():
        return None

    def is_chatgpt(target):
        return False

    def focused():
        return None

    def insert(target, text):
        return False

    class Hotkeys:
        listener = None

        def __init__(self, callback):
            self.callback = callback

        def close(self):
            if self.listener:
                self.listener.stop()

        def bind(self, keys):
            self.close()
            from pynput.keyboard import GlobalHotKeys

            def fmt(mods, key):
                return "+".join(
                    [f"<{s}>" for s in mods] + [key if len(key) == 1 else f"<{key}>"]
                )

            self.listener = GlobalHotKeys(
                {fmt(*v): lambda k=k: self.callback(k) for k, v in keys.items()}
            )
            self.listener.start()
            return []


def startup(enable):
    args = [sys.executable]
    if not getattr(sys, "frozen", False):
        args += [str(ROOT / "launch.py")]
    args.append("--tray")
    if os.name == "nt":
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            if enable:
                winreg.SetValueEx(
                    key, "PromptFlowAI", 0, winreg.REG_SZ, subprocess.list2cmdline(args)
                )
            else:
                try:
                    winreg.DeleteValue(key, "PromptFlowAI")
                except FileNotFoundError:
                    pass
        return
    mac = sys.platform == "darwin"
    path = Path.home() / (
        "Library/LaunchAgents/local.promptflow.ai.plist"
        if mac
        else ".config/autostart/promptflow-ai.desktop"
    )
    if not enable:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    if mac:
        path.write_bytes(
            plistlib.dumps(
                dict(Label="local.promptflow.ai", ProgramArguments=args, RunAtLoad=True)
            )
        )
    else:
        path.write_text(
            "[Desktop Entry]\nType=Application\nName=PromptFlow AI\nExec="
            + shlex.join(args)
            + "\n"
        )
