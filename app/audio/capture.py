import queue, time
from collections import deque
import numpy as np
from app.services.models import check
from app.ai.vad.detector import Detector

MODEL_RATE = 16000
FRAME_SIZE = 512


def devices():
    import sounddevice as sd

    return {
        f"{d['name']} · {sd.query_hostapis(d['hostapi'])['name']}": i
        for i, d in enumerate(sd.query_devices())
        if d["max_input_channels"]
    }


def select(name, available):
    if name == "Default":
        return None
    if name not in available:
        raise ValueError("Microphone disconnected. Select a new input in Settings.")
    return available[name]


def input_formats(device):
    """Prefer the selected endpoint's mix rate, including shared-mode WASAPI."""
    import sounddevice as sd

    try:
        info = sd.query_devices(device, "input")
    except sd.PortAudioError as exc:
        raise ValueError(
            "No microphone available. Select an input in Settings → Voice."
        ) from exc
    native = round(info["default_samplerate"])
    maximum = int(info["max_input_channels"])
    if maximum < 1:
        raise ValueError(
            "This device has no microphone input. Choose another in Settings → Voice."
        )
    for rate in dict.fromkeys(
        (native, MODEL_RATE, 48000, 44100, 32000, 24000, 22050, 8000)
    ):
        if rate <= 0:
            continue
        for channels in dict.fromkeys((1, min(2, maximum), maximum)):
            yield dict(
                device=device, samplerate=rate, channels=channels, dtype="float32"
            )


def open_input(device, callback, stop, finish):
    """Negotiate before starting. Retry only unsupported formats on the same mic."""
    import sounddevice as sd

    last_error = None
    for fmt in input_formats(device):
        check(stop)
        if finish.is_set():
            raise ValueError("Hold until the microphone is ready.")
        rate = fmt["samplerate"]
        try:
            stream = sd.InputStream(
                **fmt,
                blocksize=round(rate * FRAME_SIZE / MODEL_RATE),
                callback=callback,
            )
            return stream, rate
        except sd.PortAudioError as exc:
            # PortAudio invalid channel count, sample rate or sample format.
            if len(exc.args) < 2 or exc.args[1] not in (-9998, -9997, -9994):
                raise
            last_error = exc
    raise ValueError(
        "No compatible microphone format. Select another input in Settings → Voice."
    ) from last_error


def speech_frames(blocks, rate):
    """Downmix and resample continuously, then frame for Silero, preserving the tail."""
    converter = None
    if rate != MODEL_RATE:
        import av

        converter = av.AudioResampler(
            format="flt", layout="mono", rate=MODEL_RATE, threads=1
        )

    def converted():
        for block in blocks:
            if not len(block):
                continue
            mono = (
                block[:, 0]
                if block.shape[1] == 1
                else block.mean(axis=1, dtype=np.float32)
            )
            if converter is None:
                yield mono
                continue
            source = av.AudioFrame.from_ndarray(
                np.ascontiguousarray(mono[None, :]), format="flt", layout="mono"
            )
            source.sample_rate = rate
            for frame in converter.resample(source):
                yield frame.to_ndarray()[0]
        if converter is not None:
            for frame in converter.resample(None):
                yield frame.to_ndarray()[0]

    pending = np.empty(0, dtype=np.float32)
    for samples in converted():
        if pending.size:
            samples = np.concatenate((pending, samples))
        used = (len(samples) // FRAME_SIZE) * FRAME_SIZE
        for start in range(0, used, FRAME_SIZE):
            yield samples[start : start + FRAME_SIZE]
        pending = samples[used:]
    if pending.size:
        yield np.pad(pending, (0, FRAME_SIZE - pending.size))


def capture(
    cfg, stop, finish, level, partial=None, test=False, manual=False, opened=None
):
    import sounddevice as sd

    device = select(cfg.microphone, devices())
    frames = queue.Queue(maxsize=900)
    ended = object()

    def receive(buf, count, timing, status):
        if finish.is_set() or stop.is_set():
            try:
                frames.put_nowait(ended)
            except queue.Full:
                pass
            raise sd.CallbackStop
        try:
            frames.put_nowait(None if status.input_overflow else buf.copy())
        except queue.Full:
            pass

    audio = []
    pre = deque(maxlen=14)
    last = 0
    check(stop)
    if finish.is_set():
        raise ValueError("Hold until the microphone is ready.")

    def incoming(mic):
        while True:
            check(stop)
            if finish.is_set() and frames.empty():
                break
            try:
                frame = frames.get(timeout=1)
            except queue.Empty:
                check(stop)
                if finish.is_set():
                    break
                raise ValueError(
                    "No input. Check microphone connection and permissions."
                )
            if frame is ended:
                break
            if frame is None or (not mic.active and not finish.is_set()):
                raise ValueError("Audio input interrupted. Retry or switch microphone.")
            yield frame

    stream, rate = open_input(device, receive, stop, finish)
    with stream as mic:
        start = time.monotonic()
        if opened and mic.active:
            opened()
        # Cold ONNX initialization runs while the stream buffers the opening words.
        detector = None if test else Detector()
        for frame in speech_frames(incoming(mic), rate):
            check(stop)
            level(min(1.0, float(np.sqrt(np.mean(frame**2))) * 10))
            if test:
                if time.monotonic() - start > 5:
                    break
                continue
            frame = frame - frame.mean()
            end = detector.feed(frame)
            if detector.voiced == 0:
                pre.append(frame)
                if time.monotonic() - start > 15:
                    raise ValueError("No speech detected. Try again.")
                continue
            if not audio:
                audio.extend(pre)
            audio.append(frame)
            if (
                (end and not manual)
                or len(audio) >= 5625
                or (manual and detector.quiet >= 935)
            ):
                break
            if (
                partial
                and not finish.is_set()
                and len(audio) - last > 80
                and frames.qsize() < 4
            ):
                last = len(audio)
                partial(np.concatenate(audio[-400:]))
    check(stop)
    if test:
        return
    if not audio or detector.voiced < 4:
        raise ValueError("No clear speech detected.")
    return np.concatenate(audio)
