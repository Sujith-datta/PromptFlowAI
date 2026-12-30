import time
from app.services.models import check
from app.hardware.runtime import threads


class Speech:
    def __init__(self, models):
        self.models = models
        self.key = self.handle = None
        self.metrics = {}

    def close(self):
        self.key = self.handle = None

    def load(self, cfg, stop):
        key = cfg.speech
        if (cfg.low or not self.models.ready(key)) and self.models.ready("Base"):
            key = "Base"
        if self.key == (key, threads(cfg)):
            return
        self.close()
        path = self.models.validated(key, stop)
        from faster_whisper import WhisperModel

        check(stop)
        self.handle = WhisperModel(
            str(path),
            device="cpu",
            compute_type="int8",
            cpu_threads=threads(cfg),
            local_files_only=True,
        )
        self.key = (key, threads(cfg))

    def recognize(self, audio, cfg, stop, partial=False):
        check(stop)
        t = time.monotonic()
        lang = {"English": "en", "Telugu": "te", "Hindi": "hi"}.get(cfg.language)
        segments, info = self.handle.transcribe(
            audio,
            beam_size=1 if partial else 3,
            language=lang,
            condition_on_previous_text=False,
            vad_filter=False,
        )
        words = []
        for segment in segments:
            check(stop)
            words.append(segment.text.strip())
        self.metrics = {
            "Recognition": f"{time.monotonic() - t:.2f} s",
            "Detected language": info.language,
        }
        return " ".join(words).strip()
