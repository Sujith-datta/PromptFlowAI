"""Local consent records and elastic per-user storage."""

import json, re, time, base64, shutil, uuid
from app.core.protect import protect, reveal
from app.ai.conversation.interview import Memory
from pydantic import BaseModel

LIMITS = {
    "Conversations": 400,
    "Prompts": 300,
    "Preferences": 50,
    "Embeddings": 600,
    "Feedback": 150,
    "Examples": 250,
    "Adapters": 250,
}
SENSITIVE = re.compile(
    r"(?i)(password|passphrase|passwd|one.time (?:pass|code)|\botp\b|\bpin\b|cvv|bank|account number|credit card|debit card|private key|auth(?:orization)?[: ]|bearer\s|secret|token\b|api[ _-]?key|(?:sk|ghp|hf)[_-][\w-]{8,}|[\w.+-]+@[\w.-]+\.\w+|(?:\d[\s-]?){7,}|[a-z0-9_/-]{32,}|पासवर्ड|పాస్‌వర్డ్|బ్యాంకు|बैंक)"
)


def safe(text):
    if SENSITIVE.search(text):
        raise ValueError(
            "Potentially private details detected. Cannot use this item for memory or training."
        )
    return text


def edit_summary(old, new):
    def words(text):
        return re.findall(r"[\w+#]+", text.casefold())

    before, after = words(old), words(new)
    added = sorted(set(after) - set(before))

    def count(text, pattern):
        return len(re.findall(pattern, text, re.I | re.M))

    diff = {
        "vocabulary": ", ".join(added[:8]),
        "length": len(after) - len(before),
        "structure": new.count("\n") - old.count("\n"),
    }
    for key, pat in {
        "formatting": r"^\s*(?:[-*#]|\d+\.)",
        "technical depth": r"\b(?:api|schema|latency|test|endpoint|architecture|database|class)\b",
        "requirements": r"\b(?:must|include|require|ensure|should|avoid)\b",
        "tone": r"\b(?:please|kindly|formal|friendly|concise|direct)\b",
    }.items():
        diff[key] = count(new, pat) - count(old, pat)
    return diff


def summarize(mem):
    safe(mem.model_dump_json())
    values = [mem.objective, *mem.requirements, *mem.preferences, *mem.constraints]
    return safe(" · ".join(dict.fromkeys(v.strip() for v in values if v.strip()))[:600])


class Backup(BaseModel):
    version: int
    notes: list[tuple[str, str, bool]]
    states: list[tuple[str, str, bool]]
    feedback: list[tuple[str, int, str]]
    examples: list[tuple[str, str]]


class Personal:
    def __init__(self, history, folder):
        self.db = history.db
        self.folder = folder
        self.history = history
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY,kind TEXT,body TEXT,enabled INTEGER,confidence REAL,stamp INTEGER,vector TEXT,source TEXT,score INTEGER);
        CREATE TABLE IF NOT EXISTS feedback(thread TEXT PRIMARY KEY,score INTEGER,detail TEXT,stamp INTEGER);
        CREATE TABLE IF NOT EXISTS examples(thread TEXT PRIMARY KEY,body TEXT,stamp INTEGER);
        """)

    def size(self):
        return sum(
            p.stat().st_size
            for p in self.folder.rglob("*")
            if "models" not in p.relative_to(self.folder).parts and p.is_file()
        )

    def reserve(self, cfg, n):
        if self.size() + n * 4 + 32768 > cfg.storage * 1_000_000:
            raise ValueError(
                "Storage limit reached. Remove personal data or increase the My AI limit."
            )
        if shutil.disk_usage(self.folder).free < n * 4 + 32_000_000:
            raise ValueError("Low disk space. Personal data was not saved.")

    def dashboard(self, cfg):
        one = lambda sql: self.db.execute(sql).fetchone()[0] or 0
        notes = [
            dict(
                id=i,
                kind=k,
                body=reveal(b),
                enabled=bool(e),
                confidence=c,
                vector=bool(v),
                score=r,
            )
            for i, k, b, e, c, v, r in self.db.execute(
                "SELECT id,kind,body,enabled,confidence,vector,score FROM notes ORDER BY stamp DESC"
            )
        ]
        sizes = [
            one("SELECT SUM(length(state)+length(title)) FROM versions"),
            one("SELECT SUM(length(prompt)) FROM versions"),
            one("SELECT SUM(length(body)) FROM notes"),
            one("SELECT SUM(length(vector)) FROM notes"),
            one("SELECT SUM(length(detail)+16) FROM feedback"),
            one("SELECT SUM(length(body)) FROM examples"),
            sum(
                p.stat().st_size
                for p in (self.folder / "adapters").rglob("*")
                if p.is_file()
            ),
        ]
        stamp = one(
            "SELECT max(stamp) FROM (SELECT stamp FROM notes UNION ALL SELECT stamp FROM examples UNION ALL SELECT stamp FROM feedback)"
        )
        used = self.size()
        return dict(
            notes=notes,
            total=one("SELECT count(DISTINCT thread) FROM versions"),
            examples=one("SELECT count(*) FROM examples"),
            feedback=one("SELECT count(*) FROM feedback"),
            updated=time.strftime("%Y-%m-%d %H:%M", time.localtime(stamp))
            if stamp
            else "No updates yet",
            storage=f"{used / 1e6:.2f} MB of {cfg.storage} MB",
            ratio=used / (cfg.storage * 1e6),
            distribution=[
                dict(
                    name=k,
                    usage=f"{size / 1e6:.3f} MB",
                    target=round(v * cfg.storage / 2000, 1),
                )
                for (k, v), size in zip(LIMITS.items(), sizes)
            ],
        )

    def note(
        self,
        kind,
        body,
        enabled=True,
        vector=None,
        source="",
        score=0,
        confidence=1,
        identity=0,
    ):
        safe(kind + " " + body)
        body = " ".join(body.split())
        if not body or len(body) > 600 or len(kind) > 60:
            raise ValueError("Enter a preference of 1–600 characters.")
        for i, other in self.db.execute(
            "SELECT id,body FROM notes WHERE id<>?", (identity,)
        ):
            if reveal(other).casefold() == body.casefold():
                raise ValueError("Already remembered.")
        now = int(time.time())
        raw = (
            protect(base64.b64encode(vector.tobytes()).decode())
            if vector is not None
            else ""
        )
        with self.db:
            if identity:
                self.db.execute(
                    "UPDATE notes SET kind=?,body=?,enabled=?,confidence=1,vector=?,stamp=? WHERE id=?",
                    (kind, protect(body), enabled, raw, now, identity),
                )
            else:
                self.db.execute(
                    "INSERT INTO notes(kind,body,enabled,confidence,stamp,vector,source,score) VALUES(?,?,?,?,?,?,?,?)",
                    (kind, protect(body), enabled, confidence, now, raw, source, score),
                )

    def inputs(self):
        preferences = []
        vectors = []
        for kind, body, vector, stamp, score in self.db.execute(
            "SELECT kind,body,vector,stamp,score FROM notes WHERE enabled=1 AND score>=0 ORDER BY stamp DESC"
        ):
            if vector:
                vectors.append(
                    (reveal(body), base64.b64decode(reveal(vector)), stamp, score)
                )
            elif kind != "Interaction" and len(preferences) < 6:
                preferences.append(kind + ": " + reveal(body)[:140])
        return preferences, vectors

    def rate(self, thread, score, changes):
        if score not in (-2, -1, 1, 2) or not thread:
            raise ValueError("Open a saved prompt to give feedback.")
        detail = safe(json.dumps(changes, ensure_ascii=False))
        now = int(time.time())
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO feedback VALUES(?,?,?,?)",
                (thread, score, protect(detail), now),
            )
            self.db.execute(
                "UPDATE notes SET score=?,stamp=? WHERE source=?", (score, now, thread)
            )
        if score > 0 and changes:
            direction = 1 if changes["length"] > 0 else -1
            count = sum(
                1
                for row in self.db.execute("SELECT detail FROM feedback WHERE score>0")
                if json.loads(reveal(row[0])).get("length", 0) * direction >= 10
            )
            if count >= 3:
                try:
                    self.note(
                        "Length",
                        "Prefer more detailed prompts."
                        if direction > 0
                        else "Prefer shorter prompts.",
                        False,
                        confidence=min(0.95, 0.5 + 0.08 * count),
                    )
                except ValueError:
                    pass

    def approve(self, thread, mem):
        if not thread or not mem.prompt:
            raise ValueError("Select a saved prompt first.")
        safe(mem.model_dump_json())
        pair = json.dumps(
            {
                "input": mem.conversation_history,
                "target": mem.target_platform,
                "output": mem.prompt,
            },
            ensure_ascii=False,
        )
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO examples VALUES(?,?,?)",
                (thread, protect(pair), int(time.time())),
            )

    def expire(self, days):
        if days:
            with self.db:
                self.db.execute(
                    "DELETE FROM versions WHERE favourite=0 AND created<datetime('now','localtime',?)",
                    ("-" + str(int(days)) + " days",),
                )

    def clear(self, scope):
        with self.db:
            if scope in ("all", "training"):
                self.db.execute("DELETE FROM examples")
            if scope == "all":
                self.db.execute("DELETE FROM feedback")
                self.db.execute("DELETE FROM notes")
        if scope in ("all", "training"):
            root = self.folder / "adapters"
            if (
                root.exists()
                and root.resolve().parent == self.folder.resolve()
                and not root.is_symlink()
            ):
                shutil.rmtree(root)
        self.db.execute("VACUUM")

    def export(self, path):
        backup = Backup(
            version=1,
            notes=[
                (k, reveal(b), bool(e))
                for k, b, e in self.db.execute("SELECT kind,body,enabled FROM notes")
            ],
            states=[
                (k, reveal(s), bool(f))
                for k, s, f in self.db.execute(
                    "SELECT thread,state,favourite FROM versions ORDER BY id"
                )
            ],
            feedback=[
                (t, s, reveal(d))
                for t, s, d in self.db.execute(
                    "SELECT thread,score,detail FROM feedback"
                )
            ],
            examples=[
                (t, reveal(s))
                for t, s in self.db.execute("SELECT thread,body FROM examples")
            ],
        )
        path.write_text(backup.model_dump_json(), encoding="utf8")

    def restore(self, path, cfg):
        if path.stat().st_size > 100_000_000:
            raise ValueError("Import exceeds 100 MB.")
        self.reserve(cfg, path.stat().st_size)
        data = Backup.model_validate_json(path.read_bytes())
        if data.version != 1:
            raise ValueError("Unsupported backup version")
        ids = {}
        states = [
            (
                ids.setdefault(thread, uuid.uuid4().hex),
                Memory.model_validate_json(state),
                fav,
            )
            for thread, state, fav in data.states
        ]
        for thread, mem, fav in states:
            self.history.save(mem, thread)
            if fav:
                with self.db:
                    self.db.execute(
                        "UPDATE versions SET favourite=1 WHERE thread=?", (thread,)
                    )
        for kind, body, enabled in data.notes:
            try:
                self.note(kind, body, False)
            except ValueError:
                continue
        # Imported preferences are disabled. Training consent is never imported.
        with self.db:
            for t, s, d in data.feedback:
                if t in ids and s in (-2, -1, 1, 2) and isinstance(json.loads(d), dict):
                    self.db.execute(
                        "INSERT OR IGNORE INTO feedback VALUES(?,?,?,?)",
                        (ids[t], s, protect(safe(d)), int(time.time())),
                    )
