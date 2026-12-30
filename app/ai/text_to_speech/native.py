import sys
from PySide6.QtCore import QObject, Signal, QTimer


class Narrator(QObject):
    finished = Signal()

    def __init__(self):
        super().__init__()
        self.engine = None
        self.voices = {}
        self.outputs = {}
        self.busy = False
        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.poll)

    def prepare(self):
        if self.engine:
            return
        if sys.platform == "win32":
            import win32com.client

            e = win32com.client.Dispatch("SAPI.SpVoice")
            try:
                self.voices = {v.GetDescription(): v for v in e.GetVoices("", "")}
            except Exception:
                self.voices = {e.Voice.GetDescription(): e.Voice}
            try:
                self.outputs = {
                    o.GetDescription(): o for o in e.GetAudioOutputs("", "")
                }
            except Exception:
                self.outputs = {}
            self.default = e.AudioOutput
        else:
            from PySide6.QtTextToSpeech import QTextToSpeech

            e = QTextToSpeech(self)
            self.voices = {v.name(): v for v in e.allVoices()}
        self.engine = e

    def say(self, text, cfg):
        self.prepare()
        self.stop()
        e = self.engine
        if sys.platform == "win32":
            if cfg.voice in self.voices:
                e.Voice = self.voices[cfg.voice]
            if self.outputs:
                e.AudioOutput = self.outputs.get(cfg.speaker, self.default)
            e.Volume = cfg.volume
            e.Rate = round(cfg.speed / 10)
            e.Speak(text, 1 | 16)  # async, literal plain text only
        else:
            if cfg.voice in self.voices:
                e.setVoice(self.voices[cfg.voice])
            e.setVolume(cfg.volume / 100)
            e.setRate(cfg.speed / 100)
            e.say(text)
        self.busy = True
        self.timer.start()

    def poll(self):
        e = self.engine
        if sys.platform == "win32":
            done = e.WaitUntilDone(0)
        else:
            done = e.state() in (e.State.Ready, e.State.Error)
        if done:
            self.timer.stop()
            self.busy = False
            self.finished.emit()

    def stop(self):
        self.timer.stop()
        if self.busy:
            self.busy = False
            if sys.platform == "win32":
                self.engine.Speak("", 3 | 16)
            else:
                self.engine.stop()
