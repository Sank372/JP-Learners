"""Turn the JMdict download into data/words.db."""
import gzip
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
COMMON = {"ichi1", "news1", "spec1", "spec2", "gai1"}


def elements():
    """The dictionary's XML, one finished element at a time, so it never fills the memory."""
    parser = ET.XMLPullParser(("start", "end"))
    with gzip.open(DATA / "source" / "JMdict_e.gz", "rt", encoding="utf-8") as f:
        head = ""
        while "]>" not in head:
            head += f.read(1 << 16)
        head, rest = head.split("]>", 1)
        # Keep the short codes (&v1;) instead of the long descriptions they stand for.
        parser.feed(re.sub(r'<!ENTITY (\S+) ".*?">', r'<!ENTITY \1 "\1">', head) + "]>" + rest)
        root = None
        while True:
            for event, e in parser.read_events():
                if root is None:
                    root = e
                elif event == "end":
                    yield e
                    if e.tag == "entry":
                        root.clear()
            if not (more := f.read(1 << 16)):
                return
            parser.feed(more)


def entries():
    for e in elements():
        if e.tag != "entry":
            continue
        pos, senses = [], []
        for s in e.iter("sense"):
            pos = [p.text for p in s.iter("pos")] or pos  # left out when same as the sense before
            glosses = [g.text for g in s.iter("gloss") if g.text]
            if glosses:
                senses.append({"pos": pos, "gloss": glosses, "misc": [m.text for m in s.iter("misc")]})
        kanji = [(k.findtext("keb"), "sK" in [i.text for i in k.iter("ke_inf")]) for k in e.iter("k_ele")]
        kana = [(r.findtext("reb"), "sk" in [i.text for i in r.iter("re_inf")]) for r in e.iter("r_ele")]
        priority = {p.text for tag in ("ke_pri", "re_pri") for p in e.iter(tag)}
        yield (int(e.findtext("ent_seq")), {f for f, _ in kanji + kana}, {
            "kanji": [f for f, hidden in kanji if not hidden],
            "kana": [f for f, hidden in kana if not hidden],
            "common": len(priority & COMMON),
            "senses": senses,
        })


def main() -> None:
    out = DATA / "words.db.part"  # renamed once complete, so a half-built file is never used
    out.unlink(missing_ok=True)
    con = sqlite3.connect(out)
    con.execute("CREATE TABLE entry (id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    con.execute("CREATE TABLE form (form TEXT, entry INTEGER, PRIMARY KEY (form, entry)) WITHOUT ROWID")
    count = 0
    for id, forms, data in entries():
        count += 1
        con.execute("INSERT INTO entry VALUES (?, ?)", (id, json.dumps(data, ensure_ascii=False)))
        con.executemany("INSERT INTO form VALUES (?, ?)", [(f, id) for f in forms])
    con.commit()
    con.close()
    out.replace(DATA / "words.db")
    print(f"{count} dictionary entries")


if __name__ == "__main__":
    main()
