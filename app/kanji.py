"""Look up kanji facts (KANJIDIC2) and stroke order (KanjiVG)."""
import json
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "kanji.db"


def lookup(char: str) -> dict | None:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        row = con.execute("SELECT facts FROM kanji WHERE char = ?", (char,)).fetchone()
    finally:
        con.close()
    return json.loads(row[0]) if row else None
