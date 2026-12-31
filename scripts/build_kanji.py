"""Turn the KANJIDIC2 and KanjiVG downloads into data/kanji.db."""
import gzip
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def read_strokes() -> dict[str, list[str]]:
    strokes = {}
    with gzip.open(DATA / "source" / "kanjivg-20260714.xml.gz") as f:
        for kanji in ET.parse(f).getroot().iter("kanji"):
            # Plain entries only: "kvg:kanji_06620", not variant forms.
            m = re.fullmatch(r"kvg:kanji_([0-9a-f]+)", kanji.get("id", ""))
            if m:
                paths = [(int(p.get("id").rsplit("-s", 1)[1]), p.get("d")) for p in kanji.iter("path")]
                strokes[chr(int(m[1], 16))] = [d for _, d in sorted(paths)]
    return strokes


def main() -> None:
    strokes = read_strokes()
    rows = []
    with gzip.open(DATA / "source" / "kanjidic2.xml.gz") as f:
        for c in ET.parse(f).getroot().iter("character"):
            char = c.findtext("literal")
            grade = c.findtext("misc/grade")
            facts = {
                "char": char,
                # Meanings without a language tag are the English ones.
                "meanings": [m.text for m in c.iter("meaning") if not m.get("m_lang")],
                "on": [r.text for r in c.iter("reading") if r.get("r_type") == "ja_on"],
                "kun": [r.text for r in c.iter("reading") if r.get("r_type") == "ja_kun"],
                "stroke_count": int(c.findtext("misc/stroke_count")),
                "grade": int(grade) if grade else None,
                "strokes": strokes.get(char, []),
            }
            rows.append((char, json.dumps(facts, ensure_ascii=False)))

    out = DATA / "kanji.db.part"  # renamed once complete, so a half-built file is never used
    out.unlink(missing_ok=True)
    con = sqlite3.connect(out)
    con.execute("CREATE TABLE kanji (char TEXT PRIMARY KEY, facts TEXT NOT NULL)")
    con.executemany("INSERT INTO kanji VALUES (?, ?)", rows)
    con.commit()
    con.close()
    out.replace(DATA / "kanji.db")
    drawn = sum(1 for char, _ in rows if strokes.get(char))
    print(f"{len(rows)} kanji, {drawn} with stroke order")


if __name__ == "__main__":
    main()
