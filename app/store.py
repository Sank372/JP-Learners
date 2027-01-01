"""History and daily request counts, in one SQLite file."""
import json
import sqlite3
import threading
from datetime import date, datetime

from app.translate import QUICK

SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY, text TEXT NOT NULL, model TEXT NOT NULL, result TEXT NOT NULL,
    created TEXT NOT NULL,
    UNIQUE (text, model));
CREATE TABLE IF NOT EXISTS requests (day TEXT NOT NULL, model TEXT NOT NULL);
"""
class Store:
    def __init__(self, path, today=date.today):
        self._con = sqlite3.connect(path, check_same_thread=False)
        self._con.row_factory = sqlite3.Row
        self._con.executescript(SCHEMA)
        if any(c["name"] == "reliable" for c in self._con.execute("PRAGMA table_info(history)")):
            self._con.execute("ALTER TABLE history DROP COLUMN reliable")  # from the first version
        self._lock = threading.Lock()
        self._today = today

    def _run(self, sql: str, args=()) -> list[dict]:
        with self._lock, self._con:
            return [dict(r) for r in self._con.execute(sql, args)]

    # History

    @staticmethod
    def _entry(row: dict) -> dict:
        return row | {"result": json.loads(row["result"])}

    def find(self, text: str, model: str) -> dict | None:
        """A saved answer from this model, or from any slower one if it is the quick one."""
        rows = self._run("SELECT * FROM history WHERE text = ? AND (model = ? OR ? = ?) ORDER BY model = ?",
                         (text, model, model, QUICK, QUICK))
        return self._entry(rows[0]) if rows else None

    def get(self, id: int) -> dict | None:
        rows = self._run("SELECT * FROM history WHERE id = ?", (id,))
        return self._entry(rows[0]) if rows else None

    def save(self, text: str, model: str, result: dict) -> dict:
        """Keep one answer for each sentence: the newest."""
        self._run("DELETE FROM history WHERE text = ?", (text,))
        self._run(
            "INSERT INTO history (text, model, result, created) "
            "VALUES (?, ?, ?, ?)",
            (text, model, json.dumps(result, ensure_ascii=False),
             datetime.now().isoformat(timespec="seconds")))
        return self.find(text, model)

    def history(self) -> list[dict]:
        return self._run(
            "SELECT id, model, created, json_extract(result, '$.japanese') AS japanese, "
            "json_extract(result, '$.natural') AS natural, json_extract(result, '$.tone') AS tone "
            "FROM history ORDER BY id DESC")

    def delete(self, id: int) -> None:
        self._run("DELETE FROM history WHERE id = ?", (id,))

    # Requests are counted apart from history, so deleting an entry doesn't change the count.

    def add_request(self, model: str) -> None:
        self._run("INSERT INTO requests VALUES (?, ?)", (self._today().isoformat(), model))

    def requests_today(self) -> int:
        return self._run("SELECT COUNT(*) AS n FROM requests WHERE day = ?",
                         (self._today().isoformat(),))[0]["n"]
