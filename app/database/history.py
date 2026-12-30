import sqlite3, uuid
from app.ai.conversation.interview import Memory
from app.core.protect import protect, reveal


class History:
    def __init__(self, folder):
        self.db = sqlite3.connect(folder / "history.sqlite3")
        self.db.executescript("""
        PRAGMA secure_delete=ON;
        CREATE TABLE IF NOT EXISTS versions (
        id INTEGER PRIMARY KEY, thread TEXT NOT NULL, created TEXT DEFAULT (datetime('now','localtime')),
        category TEXT, platform TEXT, title TEXT, prompt TEXT, state TEXT, favourite INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS by_thread ON versions(thread,id);""")

    def save(self, memory, thread=None):
        thread = thread or uuid.uuid4().hex
        with self.db:
            self.db.execute(
                "INSERT INTO versions(thread,category,platform,title,prompt,state,favourite) VALUES(?,?,?,?,?,?,coalesce((SELECT max(favourite) FROM versions WHERE thread=?),0))",
                (
                    thread,
                    memory.category,
                    memory.target_platform,
                    protect(memory.objective[:140]),
                    protect(memory.prompt),
                    protect(memory.model_dump_json()),
                    thread,
                ),
            )
        return thread

    def list(self, query="", category="", favourite=False, thread="", limit=0):
        self.db.row_factory = sqlite3.Row
        results = []
        for row in self.db.execute(
            """SELECT id,thread,created,title,prompt,category,platform,favourite
        FROM versions WHERE (?='' OR category=?) AND favourite>=?
        AND ((?='' AND id IN (SELECT max(id) FROM versions GROUP BY thread)) OR thread=?) ORDER BY id DESC""",
            (category, category, int(favourite), thread, thread),
        ):
            item = dict(row)
            item["title"] = reveal(item["title"])
            prompt = reveal(item.pop("prompt"))
            if query.casefold() in (item["title"] + " " + prompt).casefold():
                results.append(dict(item, summary=prompt[:200]))
                if limit and len(results) >= limit:
                    break
        return results

    def get(self, id):
        row = self.db.execute(
            "SELECT thread,state FROM versions WHERE id=?", (id,)
        ).fetchone()
        return row[0], Memory.model_validate_json(reveal(row[1]))

    def star(self, thread):
        with self.db:
            self.db.execute(
                "UPDATE versions SET favourite=1-favourite WHERE thread=?", (thread,)
            )

    def delete(self, thread=None):
        with self.db:
            self.db.execute(
                "DELETE FROM versions WHERE ? IS NULL OR thread=?", (thread, thread)
            )
        if thread is None:
            self.db.execute("VACUUM")
