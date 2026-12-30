"""Synthesize a known Windows utterance straight to disk. No microphone."""

from pathlib import Path
from threading import Event
import win32com.client
from app.services.models import Models
from app.core.config import Settings
from app.ai.speech_to_text.local import Speech
from app.ai.vad.detector import Detector
from faster_whisper.audio import decode_audio
import sys

voice = win32com.client.Dispatch("SAPI.SpVoice")
stream = win32com.client.Dispatch("SAPI.SpFileStream")
path = Path(".build/utterance.wav").resolve()
stream.Open(str(path), 3, False)
voice.AudioOutputStream = stream
voice.Speak("Create a website for a dental clinic.", 16)
stream.Close()
audio = decode_audio(str(path))
detector = Detector()
for i in range(0, len(audio) - 511, 512):
    detector.feed(audio[i : i + 512])
print("Speech frames", detector.voiced)
assert detector.voiced > 3
cfg = Settings(speech=sys.argv[2])
stt = Speech(Models(Path(sys.argv[1])))
stt.load(cfg, Event())
result = stt.recognize(audio, cfg, Event())
print(result, stt.metrics)
assert "clinic" in result.lower()
