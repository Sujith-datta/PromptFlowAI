from threading import Event
from types import SimpleNamespace
import numpy as np
import pytest
import sounddevice as sd

from app.audio.capture import capture, open_input, speech_frames
from app.core.config import Settings


@pytest.mark.parametrize("rate", [8000, 16000, 44100, 48000, 96000])
@pytest.mark.parametrize("channels", [1, 2])
def test_pitch_length_and_framing(rate, channels):
    samples = np.sin(2 * np.pi * 440 * np.arange(4 * rate) / rate).astype(np.float32)
    stereo = np.repeat(samples[:, None], channels, axis=1)
    blocks = list(speech_frames(np.array_split(stereo, 131), rate))
    assert all(b.shape == (512,) and b.dtype == np.float32 for b in blocks)
    signal = np.concatenate(blocks)
    assert len(signal) == 64000
    assert np.argmax(abs(np.fft.rfft(signal))) / 4 == 440
    assert (
        np.max(
            abs(
                signal[100:-100]
                - np.sin(2 * np.pi * 440 * np.arange(100, 63900) / 16000)
            )
        )
        < 0.01
    )


def test_partial_tail_and_no_input():
    assert not list(speech_frames([], 48000))
    samples = np.ones((1536 + 300, 1), dtype=np.float32)
    final = list(speech_frames([samples], 48000))
    assert len(final) == 2
    assert final[-1][99] == pytest.approx(1, abs=0.01)
    assert not final[-1][100:].any()


def test_format_fallback_same_device(monkeypatch):
    requested = []
    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda *args: dict(default_samplerate=44100, max_input_channels=2),
    )

    def open_stream(**kwargs):
        requested.append(kwargs)
        if kwargs["samplerate"] != 48000:
            raise sd.PortAudioError("Invalid sample rate", -9997)
        if kwargs["channels"] != 2:
            raise sd.PortAudioError("Invalid channel count", -9998)
        return "success"

    monkeypatch.setattr(sd, "InputStream", open_stream)
    assert open_input(9, lambda: None, Event(), Event()) == ("success", 48000)
    assert all(req["device"] == 9 for req in requested)
    assert requested[0]["samplerate"] == 44100
    assert requested[-1]["blocksize"] == 1536


def test_unsupported_sample_rate_user_message(monkeypatch):
    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda *args: dict(default_samplerate=48000, max_input_channels=1),
    )

    def unsupported(**kwargs):
        raise sd.PortAudioError("Invalid sample rate", -9997)

    monkeypatch.setattr(sd, "InputStream", unsupported)
    with pytest.raises(ValueError, match="Settings"):
        open_input(None, lambda: None, Event(), Event())


@pytest.mark.parametrize("test_mode", [False, True])
def test_48k_wasapi_capture(monkeypatch, test_mode):
    from app.audio import capture as module

    finish = Event()
    selected = "Microphone Array · Windows WASAPI"
    monkeypatch.setattr(module, "devices", lambda: {selected: 9})
    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda device, kind: dict(default_samplerate=48000, max_input_channels=2),
    )

    class Input:
        active = True

        def __init__(self, **kwargs):
            assert kwargs["device"] == 9
            assert kwargs["samplerate"] == 48000
            assert kwargs["blocksize"] == 1536
            self.callback = kwargs["callback"]

        def __enter__(self):
            for i in range(10):
                data = np.sin(np.arange(1536) * 0.25).astype("float32")
                self.callback(
                    data[:, None],
                    len(data),
                    None,
                    SimpleNamespace(input_overflow=False),
                )
            finish.set()
            return self

        def __exit__(self, *args):
            pass

    class Detector:
        voiced = 10
        quiet = 0

        def feed(self, frame):
            assert frame.shape == (512,)
            return False

    monkeypatch.setattr(sd, "InputStream", Input)
    monkeypatch.setattr(module, "Detector", Detector)
    levels = []
    result = capture(
        Settings(microphone=selected), Event(), finish, levels.append, test=test_mode
    )
    assert len(levels) == 10 and max(levels) > 0
    if test_mode:
        assert result is None
    else:
        assert result.shape == (5120,)
