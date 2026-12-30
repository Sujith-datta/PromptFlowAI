"""Explicit distribution self-test. Uses only a bundled-input string and synthesized silence."""

import json, sys, threading, traceback
from pathlib import Path
from app.core.config import Settings, data_path
from app.services.models import Models


def test_runtime():
    log = Path(".build/runtime-test.json")
    log.parent.mkdir(exist_ok=True)
    report = {}
    stop = threading.Event()
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 else data_path()
    try:
        from app.ai.llm.local import Local
        from app.ai.speech_to_text.local import Speech
        from app.ai.embeddings import Embedder
        from app.ai.vad.detector import Detector
        from app.core.protect import protect, reveal
        from app.audio.capture import devices, speech_frames, input_formats, select
        import sounddevice as sd
        import numpy as np

        models = Models(folder)
        cfg = Settings(model="Lite", speech="Base", language="English")
        report["privacy"] = reveal(protect("test")) == "test"
        if sys.platform == "win32":
            from app.integrations.windows.chatgpt import automation

            report["uia_available"] = bool(automation()[1])
        available = devices()
        report["inputs"] = len(available)
        if available and (folder / "settings.json").is_file():
            selected = json.loads((folder / "settings.json").read_bytes()).get(
                "microphone", "Default"
            )
            device = select(selected, available)
            for fmt in input_formats(device):
                try:
                    sd.check_input_settings(**fmt)
                except sd.PortAudioError:
                    continue
                report["supported_input_hz"] = fmt["samplerate"]
                break
        sample = np.zeros((48000, 2), dtype=np.float32)
        converted = list(speech_frames(np.array_split(sample, 31), 48000))
        assert len(converted) == 32 and all(
            chunk.shape == (512,) for chunk in converted
        )
        report["48k_to_16k"] = True
        report["vad"] = not Detector().feed(np.zeros(512, np.float32))
        e = Embedder(models)
        report["embedding"] = int(e.encode("Prompt for a website", stop, True).size)
        e.close()
        s = Speech(models)
        s.load(cfg, stop)
        report["silence"] = s.recognize(np.zeros(16000, np.float32), cfg, stop)
        report.update(s.metrics)
        s.close()
        local = Local(models)
        local.load(cfg, stop)
        report["text"] = local.complete(
            "Output just the word corresponding to the next number.",
            "one two three",
            stop,
        )
        report.update(local.metrics)
        local.close()
        return 0
    except Exception:
        report["error"] = traceback.format_exc()
        return 1
    finally:
        log.write_text(json.dumps(report, indent=2), encoding="utf8")
