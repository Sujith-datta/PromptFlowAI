import numpy as np
import pytest
from app.ai.vad.detector import Detector
from app.audio.capture import select
from app.ai.speech_to_text.local import Speech
from app.core.config import Settings
from threading import Event


def test_silence():
    detector = Detector()
    for i in range(60):
        assert not detector.feed(np.zeros(512, np.float32))
    assert detector.voiced == 0


def test_switch():
    assert select("Default", {}) is None
    assert select("USB", {"USB": 2}) == 2
    with pytest.raises(ValueError):
        select("USB", {})


def test_recognition_error(tmp_path):
    from app.services.models import Models

    with pytest.raises(ValueError):
        Speech(Models(tmp_path)).load(Settings(), Event())
