import os, sys, time, threading, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psutil
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, Qt
from PySide6.QtWidgets import QApplication, QFileDialog
from app.core.config import Settings, read_settings, write_json, CATALOG
from app.ai.conversation import interview
from app.ai.prompt_engine.profiles import Profiles
from app.ai.llm.local import Local
from app.ai.llm.colab import Colab
from app.core.config import ROOT
from app.ai.speech_to_text.local import Speech
from app.ai.text_to_speech.native import Narrator
from app.services.adapters import approved
from app.services.models import Models, Cancelled
from app.database.history import History
from app.database.personal import Personal, edit_summary, summarize, safe
from app.ai.embeddings import Embedder, rank
from app.hardware.runtime import hardware, GIB
from app.integrations import desktop


class Controller(QObject):
    changed = Signal()
    historyChanged = Signal()
    event = Signal(str, object)
    navigate = Signal(int)
    panel = Signal(str)
    clearText = Signal()
    level = Signal(float)
    message = Signal(str)

    def __init__(self, folder, smoke=False):
        super().__init__()
        self.folder = folder
        self.cfg = read_settings(folder)
        self.profiles = Profiles(folder)
        self.history = History(folder)
        self.personal = Personal(self.history, folder)
        self.personal.expire(self.cfg.retention)
        self.private = False
        self.changes = {}
        self.models = Models(folder)
        self.embed = Embedder(self.models)
        self.llm = Local(self.models)
        self.cloud = None
        self.cloud_draft = None
        self.colab_dir = ROOT.parent if getattr(sys, "frozen", False) else ROOT
        self.stt = Speech(self.models)
        self.tts = Narrator()
        self.tts.finished.connect(self.spoken)
        self.follow = False
        self.pool = ThreadPoolExecutor(1)
        self.downloads = ThreadPoolExecutor(1)
        self.stop = threading.Event()
        self.finish = threading.Event()
        self.pause = threading.Event()
        self.busy = self.shutting = False
        self.last = time.monotonic()
        self.mem = interview.Memory()
        self.thread = ""
        self.undo = []
        self.target = None
        self.voice_session = False
        self.voice_started = 0.0
        self.spoken_turn = False
        self.pending_input = ""
        self.held = False
        self.hotkeys = desktop.Hotkeys(lambda k: self.event.emit("key", k))
        self.data = dict(
            colabEdition=(self.colab_dir / "PromptFlow GPU.ipynb").is_file(),
            colabGPU="",
            colabClient=(self.colab_dir / "google-desktop.json").is_file(),
            status="Idle",
            retryText="",
            reviewRequired=False,
            conflicts=[],
            busy=False,
            live="",
            draft="",
            analysis="",
            error="",
            metrics={},
            devices=["Default"],
            voices=[""],
            outputs=["Default"],
            progress=0,
            downloading="",
            rows=[],
            prompt="",
            question="",
            chat=[],
            objective="",
            target="",
            category="",
            info={},
            hasUndo=False,
        )
        self.event.connect(self.handle, Qt.ConnectionType.QueuedConnection)
        self.timer = QTimer(self, interval=4000)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.smoke = smoke
        self.refresh()
        self.tick()
        if not smoke:
            self.downloads.submit(lambda: self.event.emit("hardware", hardware()))
            QTimer.singleShot(500, self.bind)
            if self.cfg.onboarded:
                QTimer.singleShot(350, lambda: self.panel.emit("show"))

    @Property("QVariantMap", notify=changed)
    def state(self):
        return self.data

    def update(self, **kwargs):
        self.data.update(kwargs)
        if os.name == "nt" and not self.smoke and "status" in kwargs:
            self.hotkeys.escape(
                not self.shutting and (self.busy or self.tts.busy or self.voice_session)
            )
        self.changed.emit()

    def refresh(self):
        self.data.update(
            adapters=["None", *sorted(approved(self.folder), reverse=True)],
            personal=self.personal.dashboard(self.cfg),
            privateMode=self.private,
            changes=str(self.changes) if self.changes else "",
        )
        rows = []
        for k, v in CATALOG.items():
            size = sum(f["size"] for f in v["files"])
            rows.append(
                dict(
                    key=k,
                    name=v["repo"].split("/")[1],
                    size=f"{size / 1e9:.2f} GB",
                    ram=f"{v['ram']} GiB",
                    ready=self.models.ready(k),
                    active=k in (self.cfg.model, self.cfg.speech),
                )
            )
        self.update(
            settings=self.cfg.model_dump(),
            models=rows,
            platforms=self.profiles.items("platforms"),
            templates=self.profiles.items("categories"),
            prompt=self.mem.prompt,
            reviewRequired=self.mem.needs_review,
            question=self.mem.question,
            chat=self.mem.conversation_history,
            objective=self.mem.objective,
            target=self.mem.target_platform,
            category=self.mem.category,
            hasUndo=bool(self.undo),
            recent=[] if self.private else self.history.list(limit=3),
            free=f"{shutil.disk_usage(self.folder).free / 1e9:.1f} GB",
            thread=self.thread,
        )

    def tick(self):
        if os.name == "nt" and not self.smoke and self.hotkeys.pending:
            remaining = self.hotkeys.retry()
            if self.data["conflicts"] != remaining:
                self.update(conflicts=remaining)
                if not remaining:
                    self.message.emit("Global shortcuts are active.")
        mem = psutil.virtual_memory()
        rss = psutil.Process().memory_info().rss
        self.update(
            ram=f"{rss / 2**20:.0f} MB",
            available=f"{mem.available / GIB:.1f} GiB",
            usage=mem.percent,
            recommend="Lite"
            if mem.available < 4.8 * GIB or mem.total < 13 * GIB
            else "Balanced",
        )
        if (
            not self.busy
            and (self.llm.handle or self.stt.handle or self.embed.net)
            and (
                time.monotonic() - self.last > 60 * self.cfg.unload
                or mem.available < GIB
                or rss > self.cfg.budget * GIB
            )
        ):
            self.unload()

    def unload(self):
        self.pool.submit(self.embed.close)
        self.pool.submit(self.llm.close)
        self.pool.submit(self.stt.close)
        self.update(metrics={})

    def bind(self):
        if self.smoke:
            return
        try:
            fail = self.hotkeys.bind(desktop.bindings(self.cfg))
            self.update(conflicts=fail)
            if fail:
                self.message.emit(
                    "Shortcut unavailable. Retrying "
                    + ", ".join(getattr(self.cfg, k) for k in fail)
                    + "."
                )
        except Exception:
            self.update(conflicts=list(desktop.bindings(self.cfg)))
            self.message.emit(
                "Global shortcuts unavailable. Check desktop permissions."
            )

    def error(self, e):
        msg = str(e)[:320] or type(e).__name__
        self.voice_session = False
        self.spoken_turn = False
        self.target = None
        self.update(error=msg, status="Error", live="", draft="")
        self.message.emit(msg)

    def submit(self, kind, fn):
        if self.busy or self.shutting:
            return
        self.stop = threading.Event()
        self.finish = threading.Event()
        self.busy = True
        self.follow = False
        self.tts.stop()
        self.update(status=kind, busy=True, live="", draft="", error="", analysis="")

        def work():
            try:
                result = fn()
            except Cancelled:
                result = None
            except Exception as exc:
                if isinstance(exc, MemoryError):
                    self.llm.close()
                    self.stt.close()
                self.event.emit("failed", exc)
                return
            self.event.emit("done", result)

        self.pool.submit(work)

    def ask(self, text, mode, *, spoken=False):
        if self.busy:
            return
        if mode == "generate" and not text:
            text = self.data["retryText"]
        self.pending_input = text if mode in ("turn", "generate", "improve") else ""
        self.spoken_turn = spoken
        if not spoken and mode in ("turn", "improve", "translate"):
            self.voice_session = False
            self.held = False
            self.target = None
        cfg = self.cfg.model_copy()
        if desktop.is_chatgpt(self.target) and cfg.platform == "Auto":
            cfg.platform = self.target.platform
        old = self.mem.model_copy(deep=True)
        cloud = self.cloud if not self.private else None
        if (
            cloud
            and (self.mem.conversation_history or self.mem.prompt)
            and self.mem is not self.cloud_draft
        ):
            self.error(
                "Start a new prompt or disconnect Colab before editing a saved conversation."
            )
            return
        prefs, vectors = (
            self.personal.inputs()
            if cfg.personalization and not self.private and not cloud
            else ([], [])
        )
        if self.private or cloud:
            cfg.instructions = ""
            cfg.adapter = "None"
        if cloud:
            cfg.followups = False

        def work():
            if cfg.low or psutil.virtual_memory().available < 5 * GIB:
                self.stt.close()
            if vectors and self.models.ready("Memory"):
                query = self.embed.encode(old.objective + " " + text, self.stop, True)
                prefs.extend(rank(query, vectors, time.time()))
                if cfg.low:
                    self.embed.close()
            return interview.run(
                cloud or self.llm,
                Profiles(ROOT / "templates") if cloud else self.profiles,
                cfg,
                old,
                text,
                mode,
                self.stop,
                lambda value: self.event.emit("stage", value),
                lambda value: self.event.emit("draft", value),
                prefs,
            )

        self.submit("Thinking" if cfg.followups else "Generating", work)

    def start_voice(self, held=False):
        if self.busy:
            return
        if self.mem.prompt or not self.voice_session and self.mem.question:
            self.reset()
        if not self.voice_session:
            self.target = desktop.chatgpt_target() if self.cfg.chatgptInsert else None
            if (self.cfg.voiceAuto or self.cfg.insertion) and self.target is None:
                try:
                    self.target = desktop.focused()
                except Exception:
                    pass
        self.voice_session = True
        self.voice_started = time.monotonic()
        self.held = held
        self.panel.emit("show")
        self.record()

    def allows_insert(self, target):
        return (
            self.cfg.chatgptInsert
            if desktop.is_chatgpt(target)
            else (self.cfg.voiceAuto or self.cfg.insertion)
        )

    def commit(self):
        target, self.target = self.target, None
        self.voice_session = False
        if target and self.allows_insert(target):
            if desktop.insert(target, self.mem.prompt):
                self.update(status="Inserted")
                QTimer.singleShot(
                    1200,
                    lambda: self.update(status="Idle")
                    if self.data["status"] == "Inserted"
                    else None,
                )
                return
        self.update(status="Prompt ready")
        self.message.emit(
            "Draft retained. Focus or editor cannot be verified. Use Copy."
        )

    def queue_insert(self):
        """While keys are being released, bind consent to this exact draft and target."""
        target, stop, document, draft = (
            self.target,
            self.stop,
            self.mem,
            self.mem.prompt,
        )
        if not target or not self.allows_insert(target):
            self.message.emit("Use Copy for this editor.")
            return

        def deliver():
            if (
                self.shutting
                or self.busy
                or self.stop is not stop
                or stop.is_set()
                or self.target is not target
                or self.mem is not document
                or self.mem.prompt != draft
                or not self.allows_insert(target)
            ):
                return
            self.action("insert", "")

        QTimer.singleShot(220, deliver)

    def record(self, test=False):
        if self.busy:
            if self.data["status"] == "Listening":
                self.finish.set()
            return
        cfg = self.cfg.model_copy()

        def work():
            from app.audio.capture import capture

            if not test:
                if (
                    cfg.low
                    or psutil.virtual_memory().available < 2.6 * GIB
                    or cfg.budget < 6
                ):
                    self.llm.close()

            def partial(arr):
                if not self.stt.handle:
                    return
                self.event.emit("live", self.stt.recognize(arr, cfg, self.stop, True))

            audio = capture(
                cfg,
                self.stop,
                self.finish,
                self.level.emit,
                partial,
                test,
                self.voice_session,
                opened=lambda: self.event.emit("stage", "Listening"),
            )
            if test:
                return ("tested", "")
            self.event.emit("stage", "Transcribing")
            self.stt.load(cfg, self.stop)
            utterance = self.stt.recognize(audio, cfg, self.stop)
            if not utterance:
                raise ValueError("Speech unclear. Try again or type your idea.")
            return ("speech", utterance)

        self.submit("Preparing microphone", work)

    def say(self, text, follow=False):
        if not text or self.busy:
            return
        try:
            self.follow = follow
            self.tts.say(text, self.cfg)
            self.update(status="Speaking")
        except Exception:
            self.follow = False
            self.message.emit(
                "Speech output unavailable. Check installed offline voices."
            )

    def spoken(self):
        self.update(status=self.rest())
        if self.follow:
            QTimer.singleShot(400, self.resume)

    def resume(self):
        if self.follow and self.mem.question and not self.busy:
            self.record()

    def rest(self):
        return (
            "Prompt ready"
            if self.mem.prompt
            else "Question"
            if self.mem.question
            else "Idle"
        )

    def save(self):
        if self.cfg.history and self.mem.prompt and not self.private:
            self.personal.reserve(
                self.cfg, len(self.mem.model_dump_json().encode()) * 2
            )
            self.thread = self.history.save(self.mem, self.thread)
        self.refresh()

    def reset(self):
        self.cloud_draft = None
        self.pending_input = ""
        self.data["retryText"] = ""
        self.spoken_turn = False
        self.target = None
        self.voice_session = False
        self.changes = {}
        self.mem = interview.Memory()
        self.thread = ""
        self.undo.clear()
        self.clearText.emit()
        self.update(error="", analysis="", draft="", live="", status="Idle")
        self.refresh()

    @Slot(str, object)
    def handle(self, key, value):
        if self.shutting:
            return
        if key == "hardware":
            self.update(info=value)
        elif key == "key":
            self.action(value, "hotkey" if value == "insert" else "")
        elif key in ("stage", "live", "draft"):
            if not self.stop.is_set():
                self.update(**{"status" if key == "stage" else key: value})
        elif key in ("done", "failed"):
            pending, self.pending_input = self.pending_input, ""
            self.busy = False
            self.last = time.monotonic()
            self.level.emit(0.0)
            self.update(
                busy=False,
                live="",
                draft="",
                status=self.rest(),
                metrics={**self.llm.metrics, **self.stt.metrics},
            )
            if isinstance(value, Colab):
                if self.stop.is_set():
                    self.pool.submit(value.close)
                else:
                    self.cloud = value
                    self.update(colabGPU=value.gpu)
                    self.message.emit("Connected to your Colab GPU · " + value.gpu)
                return
            if self.stop.is_set():
                return
            if key == "failed":
                if self.cloud:
                    self.disconnect_colab()
                if pending:
                    self.update(retryText=pending)
                self.error(value)
            elif isinstance(value, interview.Memory):
                self.data["retryText"] = ""
                self.changes = {}
                self.undo.append(self.mem)
                self.mem = value
                if self.cloud and not self.private:
                    self.cloud_draft = value
                self.clearText.emit()
                automatic = (
                    self.voice_session
                    and not value.question
                    and (
                        self.cfg.voiceAuto
                        or self.cfg.autoInsert
                        or desktop.is_chatgpt(self.target)
                    )
                    and self.allows_insert(self.target)
                    and not value.needs_review
                )
                self.update(status="Inserting" if automatic else self.rest())
                try:
                    self.save()
                except Exception as exc:
                    self.error(exc)
                if value.question:
                    follow = not self.held and (
                        (self.spoken_turn and self.cfg.handsfree) or self.voice_session
                    )
                    if self.cfg.speak:
                        self.say(value.question, follow)
                    elif follow:
                        self.record()
                elif self.voice_session:
                    self.voice_session = False
                    if automatic:
                        try:
                            self.commit()
                        except Exception as exc:
                            self.error(exc)
                    else:
                        self.update(status="Prompt ready")
            elif value:
                kind, payload = value
                if kind == "speech":
                    cmd = interview.command(payload)
                    if cmd in ("choose", "skip", "generate", "shorten", "expand"):
                        self.ask("", cmd, spoken=True)
                    elif cmd:
                        self.action(cmd, "")
                    elif self.cfg.inputMode == "Dictation":
                        self.handle(
                            "done",
                            interview.Memory(
                                objective=payload[:120],
                                prompt=payload,
                                ready_to_generate=True,
                                conversation_history=[
                                    dict(role="user", content=payload)
                                ],
                            ),
                        )
                    else:
                        self.ask(payload, "turn", spoken=True)
                elif kind == "remembered":
                    try:
                        self.personal.note(**payload)
                        self.refresh()
                        self.message.emit("Approved memory saved.")
                    except Exception as e:
                        self.error(e)
                elif kind == "tested":
                    self.message.emit("Microphone test complete.")
                elif kind == "analysis":
                    self.update(analysis=payload)
                elif kind == "devices":
                    self.update(devices=["Default", *payload])
        elif key == "download":
            self.update(downloading="", progress=0)
            self.refresh()
            self.message.emit(value)
        elif key == "progress":
            self.update(progress=value)

    def download(self, key):
        if self.data["downloading"] or key not in CATALOG:
            return
        self.pause = threading.Event()
        self.update(downloading=key, progress=0)

        def work():
            try:
                self.models.download(
                    key, self.pause, lambda n: self.event.emit("progress", n)
                )
                msg = key + " verified and ready."
            except Cancelled:
                msg = "Download paused. Select Download to resume."
            except Exception:
                msg = "Download or verification failed. Check connection and storage, then retry."
            self.event.emit("download", msg)

        self.downloads.submit(work)

    @Slot(str, "QVariant", result=bool)
    def setting(self, key, value):
        try:
            settings = Settings.model_validate({**self.cfg.model_dump(), key: value})
            desktop.bindings(settings)
            if key == "startup":
                desktop.startup(value)
            write_json(self.folder / "settings.json", settings.model_dump())
            self.cfg = settings
            if (
                key
                in (
                    "model",
                    "speech",
                    "custom",
                    "backend",
                    "adapter",
                    "personalization",
                )
                and not self.busy
            ):
                self.unload()
            self.refresh()
            if key in desktop.bindings(settings):
                self.bind()
            return True
        except Exception as e:
            self.message.emit(str(e)[:130])
            return False

    def cancel(self):
        if self.cloud and self.busy:
            self.disconnect_colab()
        self.pending_input = ""
        self.data["retryText"] = ""
        self.follow = False
        self.spoken_turn = False
        self.tts.stop()
        self.stop.set()
        self.voice_session = False
        self.target = None
        self.held = False
        self.update(
            status="Cancelling" if self.busy else self.rest(),
            error="",
            live="",
            draft="",
        )

    @Slot(str, "QVariant")
    def action(self, key, arg):
        try:
            self.perform(key, arg)
        except Exception as e:
            self.error(e)

    def perform(self, key, arg):
        if hasattr(arg, "toVariant"):
            arg = arg.toVariant()
        if key in ("toggle", "show"):
            self.panel.emit(key)
        elif key in ("handsKey", "ball", "hold"):
            if self.busy:
                if key != "hold" and self.data["status"] in (
                    "Listening",
                    "Preparing microphone",
                ):
                    if (
                        self.voice_session
                        and time.monotonic() - self.voice_started < 0.5
                    ):
                        self.cancel()
                    else:
                        self.finish.set()
            else:
                self.start_voice(key == "hold")
        elif key == "release":
            if self.held:
                self.finish.set()
        elif key == "ballPosition":
            self.cfg.ballX, self.cfg.ballY = map(int, arg)
            write_json(self.folder / "settings.json", self.cfg.model_dump())
        elif key == "cancel":
            self.cancel()
        elif key == "retry" and self.data["retryText"]:
            self.ask(self.data["retryText"], "turn")
        elif key == "mic":
            if self.busy and self.data["status"] == "Preparing microphone":
                self.finish.set()
            else:
                self.record()
        elif key == "finish":
            self.finish.set()
        elif key == "download":
            self.download(arg)
        elif key == "pause":
            self.pause.set()
        elif key == "filter":
            self.update(rows=self.history.list(*arg))
        elif key == "retention":
            self.setting("retention", int(arg))
        elif self.busy:
            self.message.emit("Finish or cancel the current operation first.")
        elif key == "colab" and self.data["colabEdition"]:
            self.colab_action(arg)
        elif key == "private":
            if self.cloud:
                self.disconnect_colab()
            self.cancel()
            self.private = not self.private
            self.reset()
            self.unload()
            self.navigate.emit(0)
        elif key == "pasteLast" and self.mem.prompt:
            self.target = desktop.chatgpt_target() if self.cfg.chatgptInsert else None
            if self.target is None and (self.cfg.voiceAuto or self.cfg.insertion):
                self.target = desktop.focused()
            self.commit()
        elif key in (
            "rate",
            "approve",
            "remember",
            "note",
            "toggleNote",
            "deleteNote",
            "forget",
            "optimize",
            "backup",
            "restore",
            "trainingClear",
        ):
            self.personal_action(key, arg)
        elif key in (
            "turn",
            "generate",
            "choose",
            "skip",
            "expand",
            "shorten",
            "improve",
            "variation",
            "translate",
        ):
            cmd = interview.command(arg) if key == "turn" else None
            if cmd:
                self.perform(cmd, "")
            else:
                self.ask(arg.strip(), key)
        elif key == "review" and self.mem.prompt:
            self.submit(
                "Thinking",
                lambda: (
                    "analysis",
                    interview.review(self.llm, self.cfg, self.mem, self.stop),
                ),
            )
        elif key == "reset":
            self.cancel()
            self.reset()
        elif key == "undo" and self.undo:
            self.cancel()
            self.mem = self.undo.pop()
            self.update(status=self.rest(), analysis="")
            self.refresh()
        elif key in ("copy", "copyKey", "insert") and self.mem.prompt:
            if key == "insert":
                if os.name == "nt" and arg == "hotkey":
                    self.queue_insert()
                else:
                    self.commit()
                return
            QApplication.clipboard().setText(self.mem.prompt)
            self.message.emit("Prompt copied.")
        elif key == "read":
            self.say(self.mem.prompt or self.mem.question)
        elif key == "sample":
            self.say("Speak your idea. Get the perfect prompt.")
        elif key == "test":
            self.record(True)
        elif key == "devices":
            from app.audio.capture import devices

            try:
                self.tts.prepare()
                self.update(
                    voices=["", *self.tts.voices],
                    outputs=["Default", *self.tts.outputs],
                )
            except Exception:
                self.message.emit("No native voice found.")
            self.submit("Detecting devices", lambda: ("devices", list(devices())))
        elif key == "platform":
            self.navigate.emit(0)
            self.message.emit("Choose the target below your idea, then generate.")
        elif key == "edit" and arg.strip() and arg != self.mem.prompt:
            if not self.private:
                self.changes = edit_summary(self.mem.prompt, arg)
            self.undo.append(self.mem.model_copy(deep=True))
            self.mem.prompt = arg
            self.save()
        elif key == "open":
            self.changes = {}
            self.cancel()
            self.thread, self.mem = self.history.get(int(arg))
            self.undo.clear()
            self.update(status=self.rest(), analysis="")
            self.refresh()
            self.navigate.emit(0)
        elif key == "star":
            self.history.star(arg)
            self.refresh()
        elif key == "delete":
            self.history.delete(arg or None)
            self.historyChanged.emit()
            if not arg or self.thread == arg:
                self.reset()
            self.refresh()
        elif key == "export":
            file, _ = QFileDialog.getSaveFileName(
                None, "Export prompt", "Prompt.txt", "Text (*.txt)"
            )
            if file:
                Path(file).write_text(self.mem.prompt, encoding="utf8")
        elif key == "custom":
            file, _ = QFileDialog.getOpenFileName(
                None, "Choose a trusted local model", "", "GGUF (*.gguf)"
            )
            if file:
                with open(file, "rb") as f:
                    if f.read(4) != b"GGUF":
                        raise ValueError("Invalid GGUF header")
                self.setting("custom", file)
                self.setting("model", "Advanced")
        elif key == "unload":
            self.unload()
        elif key == "remove" and arg in CATALOG and not self.data["downloading"]:

            def work():
                self.llm.close()
                self.stt.close()
                self.embed.close()
                self.models.remove(arg)
                self.event.emit("download", "Model removed.")

            self.submit("Removing model", work)
        elif key == "profile":
            self.profiles.edit(*arg)
            self.refresh()
            self.message.emit("Profile saved locally.")
        elif key == "wipe" and not self.data["downloading"]:
            self.cancel()
            if self.cfg.startup:
                desktop.startup(False)
            self.history.delete()
            self.personal.clear("all")
            self.llm.close()
            self.stt.close()
            self.embed.close()
            for name in CATALOG:
                self.models.remove(name)
            for file in [
                "settings.json",
                "settings.invalid.json",
                "categories.json",
                "platforms.json",
            ]:
                (self.folder / file).unlink(missing_ok=True)
            self.cfg = Settings()
            self.profiles = Profiles(self.folder)
            self.target = None
            self.reset()
            self.bind()
            self.navigate.emit(0)

    def personal_action(self, key, arg):
        p = self.personal
        if self.private:
            raise ValueError("End the private session first.")
        if key in ("rate", "approve", "remember", "note"):
            p.reserve(self.cfg, len(self.mem.model_dump_json().encode()) + 4096)
        if key == "rate":
            safe(self.mem.model_dump_json())
            p.rate(self.thread, int(arg), self.changes)
            self.message.emit("Feedback saved locally.")
        elif key == "approve":
            p.approve(self.thread, self.mem)
            self.message.emit("Approved this version for local training.")
        elif key in ("remember", "note"):
            if key == "remember":
                body = summarize(self.mem)
                kind, identity = "Interaction", 0
            else:
                kind, body, identity = arg
            if kind == "Interaction":
                safe(body)
                row = p.db.execute(
                    "SELECT score FROM feedback WHERE thread=?", (self.thread,)
                ).fetchone()
                self.submit(
                    "Indexing",
                    lambda: (
                        "remembered",
                        dict(
                            kind=kind,
                            body=body,
                            identity=identity,
                            source=self.thread,
                            score=row[0] if row else 0,
                            vector=self.embed.encode(body, self.stop),
                        ),
                    ),
                )
                return
            p.note(kind, body, identity=identity)
        elif key == "toggleNote":
            with p.db:
                p.db.execute(
                    "UPDATE notes SET enabled=1-enabled,stamp=? WHERE id=?",
                    (int(time.time()), arg),
                )
        elif key == "deleteNote":
            with p.db:
                p.db.execute("DELETE FROM notes WHERE id=?", (arg,))
        elif key in ("forget", "trainingClear"):
            self.unload()
            self.setting("adapter", "None")
            p.clear("all" if key == "forget" else "training")
            if key == "forget":
                self.setting("instructions", "")
                self.changes = {}
        elif key == "optimize":
            p.db.execute("VACUUM")
        elif key == "backup":
            file, _ = QFileDialog.getSaveFileName(
                None,
                "Export unencrypted personal data",
                "PromptFlow-backup.json",
                "JSON (*.json)",
            )
            if file:
                p.export(Path(file))
        elif key == "restore":
            file, _ = QFileDialog.getOpenFileName(
                None, "Import data with memories disabled", "", "JSON (*.json)"
            )
            if file:
                p.restore(Path(file), self.cfg)
        self.refresh()

    def disconnect_colab(self):
        if self.cloud:
            self.pool.submit(self.cloud.close)
        self.cloud = self.cloud_draft = None
        self.update(colabGPU="")

    def colab_action(self, action):
        import webbrowser

        if action == "open":
            webbrowser.open("https://colab.research.google.com/")
            return
        if action == "folder":
            os.startfile(str(self.colab_dir))
            return
        if action == "disconnect":
            self.disconnect_colab()
            return
        if self.private or self.cloud or action != "connect":
            return
        if self.mem.prompt or self.mem.conversation_history:
            raise ValueError("Start a new prompt before connecting Colab.")
        client = self.colab_dir / "google-desktop.json"
        if not client.exists():
            path, _ = QFileDialog.getOpenFileName(
                None,
                "Select Google OAuth Desktop client",
                "",
                "Desktop client (*.json)",
            )
            if not path:
                return
            client = Path(path)

        def start():
            cloud = Colab()
            try:
                cloud.connect(client, self.stop, lambda s: self.event.emit("stage", s))
                if self.stop.is_set() or self.shutting:
                    raise Cancelled()
                return cloud
            except Exception:
                cloud.close()
                raise

        self.unload()
        self.submit("Sign in with Google", start)

    def shutdown(self):
        self.shutting = True
        self.cancel()
        self.pause.set()
        self.hotkeys.close()
        self.pool.shutdown(wait=True)
        if self.cloud:
            self.cloud.close()
        self.downloads.shutdown(wait=True, cancel_futures=True)
        self.llm.close()
        self.stt.close()
        self.history.db.close()
