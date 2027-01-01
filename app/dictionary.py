"""JMdict on this computer: the entries behind a written form."""
import json
import re
import sqlite3
import threading
from functools import lru_cache
from pathlib import Path

from app.kana import hiragana

DB = Path(__file__).resolve().parent.parent / "data" / "words.db"
KANJI = re.compile("[\u3400-\u9fff々〆\U00020000-\U0003ffff]")
_lock = threading.Lock()
_con = None


@lru_cache(8192)
def entries(form: str) -> tuple:
    global _con
    with _lock:
        _con = _con or sqlite3.connect(f"file:{DB}?mode=ro", uri=True, check_same_thread=False)
        rows = _con.execute("SELECT data FROM form JOIN entry ON entry.id = form.entry WHERE form = ?", (form,)).fetchall()
    return tuple(json.loads(r[0]) for r in rows)


def kana_of(entry: dict | None) -> list[str]:
    return [hiragana(k) for k in entry["kana"]] if entry else []


def cut(word: str) -> tuple[str, str]:
    """A word up to its last kanji, and the kana after that: 入った is 入 + った."""
    end = max((m.end() for m in KANJI.finditer(word)), default=0)
    return word[:end], word[end:]


@lru_cache(8192)
def heads(base: str) -> dict[str, int]:
    """How the kanji of a verb or adjective can be read, and how common each reading is: ひら and あ for 開く."""
    kanji, tail = cut(base)
    found = {}
    for e in entries(base) if kanji and tail else ():
        if base in e["kanji"] and any(p.startswith(("v1", "v5", "vz", "adj-i")) for s in e["senses"] for p in s["pos"]):
            for kana in kana_of(e):
                if kana.endswith(tail):
                    head = kana[:-len(tail)]
                    found[head] = max(found.get(head, 0), e["common"])
    return found
