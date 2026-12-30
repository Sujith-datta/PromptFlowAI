import numpy as np


class Detector:
    """Stateful 16 kHz Silero v6 streaming, 32 ms frames."""

    def __init__(self):
        from faster_whisper.vad import get_vad_model

        self.net = get_vad_model().session
        self.h = np.zeros((1, 1, 128), np.float32)
        self.c = self.h.copy()
        self.tail = np.zeros(64, np.float32)
        self.quiet = self.voiced = 0

    def feed(self, frame):
        x = np.concatenate((self.tail, frame))[None, :]
        self.tail = frame[-64:]
        probs, self.h, self.c = self.net.run(
            None, {"input": x, "h": self.h, "c": self.c}
        )
        if probs.item() > 0.5:
            self.voiced += 1
            self.quiet = 0
        else:
            self.quiet += 1
        return self.voiced >= 4 and self.quiet >= 50
