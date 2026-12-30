"""Replay the synthetic SAPI sample into a disposable native EDIT without a microphone."""

from contextlib import ExitStack
import ctypes
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PySide6.QtWidgets import QApplication
import sounddevice as sd
import win32con
import win32gui
from faster_whisper.audio import decode_audio

from app.core.controller import Controller
from app.services.models import Models
from app.integrations import desktop
from app.integrations.windows.desktop import selection


def check(folder, prompt=False, rate=48000):
    app = QApplication([])
    data = decode_audio(".build/utterance.wav", sampling_rate=rate)
    block_size = round(rate * 512 / 16000)
    data = np.pad(data, (0, (-len(data)) % block_size))
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
        handle = win32gui.CreateWindowEx(
            0,
            "EDIT",
            "Before  after",
            win32con.ES_MULTILINE | win32con.ES_AUTOVSCROLL,
            0,
            0,
            320,
            80,
            0,
            0,
            0,
            None,
        )
        cleanup.callback(win32gui.DestroyWindow, handle)

        def read_fixture():
            size = win32gui.GetWindowTextLength(handle) + 1
            text = ctypes.create_unicode_buffer(size)
            ctypes.windll.user32.GetWindowTextW(ctypes.c_void_p(handle), text, size)
            return text.value

        win32gui.SendMessage(handle, win32con.EM_SETSEL, 7, 7)
        target = (handle, handle, 0, None, None, 7, 13)
        controller = Controller(Path(tmp), True)
        cleanup.callback(controller.shutdown)
        controller.cfg.insertion = controller.cfg.autoInsert = True
        controller.cfg.inputMode = "Prompt" if prompt else "Dictation"
        controller.cfg.model = "Lite"
        controller.cfg.platform = "OpenAI Codex"
        controller.cfg.speech = "Small"
        controller.stt.models = Models(folder)
        controller.llm.models = controller.stt.models
        controller.cfg.history = False
        controller.cfg.speak = False
        state = {}

        class Replay:
            active = True

            def __init__(self, **params):
                assert (
                    params["samplerate"] == rate and params["blocksize"] == block_size
                )
                self.callback = params["callback"]

            def __enter__(self):
                for block in data.reshape(-1, block_size, 1):
                    self.callback(
                        block, block_size, None, SimpleNamespace(input_overflow=False)
                    )
                state["released"] = time.monotonic()
                controller.event.emit("key", "release")
                return self

            def __exit__(self, *_):
                pass

        def fixture_target():
            return target if selection(handle) == (7, 7) else None

        with (
            patch.object(sd, "InputStream", Replay),
            patch.object(
                sd,
                "query_devices",
                return_value=dict(default_samplerate=rate, max_input_channels=2),
            ),
            patch("app.audio.capture.devices", return_value={}),
            patch.object(desktop, "focused", fixture_target),
            patch("app.integrations.windows.desktop.focused", fixture_target),
        ):
            start = time.monotonic()
            controller.action("hold", "")
            while controller.busy:
                app.processEvents()
                time.sleep(0.01)
                assert time.monotonic() - start < 120, "Timed out"
            if prompt and controller.mem.question:
                assert win32gui.GetWindowText(handle) == "Before  after"
                print(
                    "Clarification before generation",
                    controller.mem.question,
                    flush=True,
                )
                controller.action("generate", "")
                while controller.busy:
                    app.processEvents()
                    time.sleep(0.01)
                    assert time.monotonic() - start < 220, "Generation timed out"
            elapsed = time.monotonic() - state["released"]
            assert controller.data["status"] == "Inserted", controller.data["error"]
            value = controller.mem.prompt
            assert "clinic" in value.lower()
            expected = (
                "Before " + value.replace("\r\n", "\n").replace("\n", "\r\n") + " after"
            )
            assert read_fixture() == expected
            controller.action("release", "")
            controller.action("insert", "")
            assert read_fixture() == expected
            assert not controller.history.list()
            win32gui.SendMessage(handle, win32con.EM_UNDO, 0, 0)
            assert win32gui.GetWindowText(handle) == "Before  after"
            print(
                rate,
                "Hz",
                controller.cfg.inputMode,
                "release to one verified edit",
                round(elapsed, 3),
                "s",
            )
            if prompt:
                print(controller.llm.metrics, "draft characters", len(value))
            print("Recognition", controller.stt.metrics)


if __name__ == "__main__":
    check(Path(sys.argv[1]), "--prompt" in sys.argv)
