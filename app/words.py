"""Split Japanese into words with readings and meanings, on this computer.

Sudachi finds the pieces, JMdict gives the meanings, and the rules here put a verb
back together with its endings, the way a learner meets it.
"""
import json
import re
import sqlite3
import threading
from collections import namedtuple
from functools import lru_cache
from pathlib import Path

from sudachipy import Dictionary, SplitMode

from app.kana import hiragana, romaji

DB = Path(__file__).resolve().parent.parent / "data" / "words.db"
_tokenizer = Dictionary(dict="small").tokenizer(SplitMode.C)
_lock = threading.Lock()  # one tokenizer, shared by the server's threads

Piece = namedtuple("Piece", "text pos sub kind form base norm reading")

KINDS = {"名詞": "noun", "代名詞": "pronoun", "動詞": "verb", "形容詞": "adjective", "形状詞": "na-adjective",
         "副詞": "adverb", "助詞": "particle", "助動詞": "ending", "連体詞": "goes before a noun",
         "接続詞": "linking word", "感動詞": "expression", "接頭辞": "prefix", "接尾辞": "suffix"}
# JMdict's codes for each kind of word.
CODES = {"名詞": ("n", "vs", "adv", "num", "ctr", "adj-no"), "代名詞": ("pn",), "動詞": ("v",), "形容詞": ("adj-i",),
         "形状詞": ("adj-na",), "副詞": ("adv",), "連体詞": ("adj-pn", "adj-f"), "接続詞": ("conj",),
         "感動詞": ("int",), "接頭辞": ("pref",), "接尾辞": ("suf", "ctr"), "助詞": ("prt", "conj"), "助動詞": ("aux", "cop")}
MARKS = ("補助記号", "空白", "記号")

# Everyday readings where Sudachi picks the formal one.
READINGS = {"明日": "あした", "日本": "にほん", "私": "わたし", "私達": "わたしたち", "日本人": "にほんじん",
            "何か": "なにか", "何も": "なにも", "何時": "なんじ", "何人": "なんにん"}

PARTICLES = {
    "は": "as for (topic)", "が": "(marks the subject)", "を": "(marks the object)", "に": "to, at, in",
    "で": "at, by, with", "と": "with, and", "も": "also, even", "の": "’s, of", "へ": "toward", "から": "from",
    "まで": "until, as far as", "より": "than, from", "か": "(question)", "ね": "right?", "よ": "(emphasis) you know",
    "や": "and (among others)", "だけ": "only", "しか": "nothing but", "など": "and so on", "けど": "but",
    "けれど": "but", "けれども": "but", "し": "and what’s more", "って": "that; as for", "な": "(emphasis)",
    "なあ": "(feeling)", "ぞ": "(strong emphasis)", "ぜ": "(rough emphasis)", "わ": "(soft emphasis)", "さ": "(casual emphasis)",
    "ばかり": "only, just", "くらい": "about", "ぐらい": "about", "ほど": "about, as much as", "ずつ": "each, at a time",
    "こそ": "(this very one)", "さえ": "even", "とか": "things like", "でも": "even, or something", "て": "and (links)",
    "ながら": "while", "たり": "things like doing", "かな": "I wonder", "ば": "if", "のみ": "only", "すら": "even",
}
PARTICLES_BY_USE = {
    ("が", "接続助詞"): "but", ("から", "接続助詞"): "because", ("と", "接続助詞"): "when, if",
    ("の", "終助詞"): "(soft question)", ("の", "準体助詞"): "the one, the act of", ("な", "終助詞"): "(emphasis)",
}
# Set phrases that start with a particle or ending. The last piece is in dictionary form.
PATTERNS = {
    "には": "in, for (as topic)", "では": "in, at (as topic)", "とは": "as for; what is", "のに": "even though", "ので": "because",
    "という": "called; that", "といった": "such as", "って": "that; as for", "について": "about", "によって": "by, depending on",
    "による": "according to, due to", "によると": "according to", "に対して": "toward, against", "にとって": "for, to (someone)",
    "として": "as", "とともに": "together with", "んです": "(explains or asks why)", "んだ": "(explains or asks why)",
    "のです": "(explains or asks why)", "のだ": "(explains or asks why)", "かもしれる": "might", "からには": "now that",
    "だけど": "but", "だから": "so", "ですから": "so", "でも": "even, or something", "までに": "by (deadline)", "よりも": "more than",
    "のため": "because of, for", "のために": "for, because of", "じゃある": "is not", "ではある": "is not",
}
AFTER_STATEMENT = {"と": "that (what is said or thought)", "が": "but"}
# Phrases whose dictionary meaning would mislead, or that JMdict lists only as rare.
PHRASES = {
    "うちに": "while", "ことがある": "have done before", "ように": "so that; like", "ことができる": "can do", "ことにする": "decide to",
    "ことになる": "it is decided that", "ほうがいい": "had better, should", "方がいい": "had better, should",
    "いくつか": "several, some", "この方": "this person (polite)", "何時": "what time", "何人": "how many people",
}
# が and を inside a phrase are worth seeing on their own, except in these.
FIXED = ("こと", "気", "仕方", "しかた", "ほう", "方")
# With も or か after them these become words of their own: いつも always, 誰か someone.
QUESTIONS = ("いつ", "誰", "だれ", "何", "なに", "なん", "何で", "なんで", "どこ", "どれ", "どちら", "どっち", "どう", "いくら", "いくつ", "いく")
# What an ending adds to the word before it.
ENDINGS = {
    "ない": "not", "ぬ": "not", "ん": "not", "た": "past", "だ": "past", "ます": "polite", "です": "polite", "れる": "passive or can",
    "られる": "passive or can", "せる": "make or let", "させる": "make or let", "たい": "want to", "たがる": "wants to",
    "ちゃう": "end up, completely", "じゃう": "end up, completely", "てる": "ongoing", "でる": "ongoing", "とく": "do ahead",
    "う": "let’s, will", "よう": "let’s, will", "まい": "will not", "らしい": "apparently", "べし": "should", "なり": "is",
}
AFTER_TE = {
    "いる": "ongoing", "ある": "has been done", "おく": "do ahead", "しまう": "end up, completely", "みる": "try",
    "くる": "come to, start to", "いく": "go on", "くれる": "do for me", "もらう": "have someone do", "あげる": "do for someone",
    "くださる": "please", "いただく": "have someone do (humble)", "ほしい": "want someone to", "いただける": "could you",
    "もらえる": "could you", "おる": "ongoing (humble)", "いらっしゃる": "ongoing (respectful)", "やる": "do for someone",
}
AFTER_STEM = {"すぎる": "too much", "過ぎる": "too much", "始める": "start to", "はじめる": "start to", "終わる": "finish",
              "続ける": "keep on", "出す": "suddenly start", "やすい": "easy to", "にくい": "hard to", "づらい": "hard to",
              "方": "way of", "合う": "each other"}
SUFFIXES = {"さん": "Mr, Ms (polite)", "ちゃん": "(affectionate)", "くん": "(familiar, often for boys)", "君": "(familiar, often for boys)",
            "様": "(very respectful)", "さま": "(very respectful)", "達": "(plural)", "たち": "(plural)", "ら": "(plural)"}


@lru_cache(4096)
def entries(form: str) -> tuple:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        rows = con.execute("SELECT data FROM form JOIN entry ON entry.id = form.entry WHERE form = ?", (form,)).fetchall()
    finally:
        con.close()
    return tuple(json.loads(r[0]) for r in rows)


def _fits(sense: dict, codes: tuple) -> bool:
    return any(p == c or p.startswith(c) and c in ("v", "n", "vs", "adj-i", "aux", "cop") for p in sense["pos"] for c in codes)


def best_entry(form: str, codes: tuple, norm: str = "", reading: str = "") -> dict | None:
    """The entry that most likely matches, judged by kind of word, reading and how common it is."""
    kana_only = not re.search(r"[\u3400-\u9fff々]", form)

    def score(e):
        first = e["senses"][0]
        points = 8 if _fits(first, codes) else 5 if any(_fits(s, codes) for s in e["senses"]) else 0
        points += 4 * (norm in e["kanji"][:2]) + min(e["common"], 3)
        if reading:
            stem = max((len(_shared(reading, hiragana(k))) for k in e["kana"]), default=0)
            points += 5 * stem / max(len(reading), 1)
        if kana_only:
            points += 4 if not e["kanji"] or "uk" in first["misc"] else 0
        elif form == (e["kanji"] or [""])[0]:
            points += 2
        return points - 6 * bool({"arch", "obs", "rare"} & set(first["misc"]))

    found = [e for e in entries(form) if e["senses"]]
    return max(found, key=score) if found else None


def _shared(a: str, b: str) -> str:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return a[:n]


def kana_of(entry: dict | None) -> list[str]:
    return [hiragana(k) for k in entry["kana"]] if entry else []


def _senses(entry: dict | None, codes: tuple) -> list[str]:
    """Meanings that fit the kind of word first, each as one short line."""
    if not entry:
        return []
    ordered = sorted(entry["senses"], key=lambda s: not _fits(s, codes))
    return ["; ".join(s["gloss"][:4]) for s in ordered][:5]


def short(sense: str) -> str:
    """The first meaning or two, without the bracketed remarks."""
    while (shorter := re.sub(r"\s*\([^()]*\)\s*", " ", sense)) != sense:
        sense = shorter
    parts = [p.strip() for p in sense.split("; ")]
    parts = [p for p in parts if p] or [sense]
    return "; ".join(parts[:2]) if len("; ".join(parts[:2])) <= 24 else parts[0]


def _pieces(text: str) -> list[Piece]:
    with _lock:
        out = []
        for m in _tokenizer.tokenize(text):
            pos = m.part_of_speech()
            out.append(Piece(m.surface(), pos[0], pos[1], pos[4], pos[5], m.dictionary_form(),
                             m.normalized_form(), hiragana(m.reading_form())))
    for i, p in enumerate(out):
        if p.text == "何":  # なん before a t, d or n sound: 何です, 何の; otherwise なに: 何を
            follows = out[i + 1].reading[:1] if i + 1 < len(out) else ""
            out[i] = p._replace(reading="なん" if follows and follows in "たちつてとだぢづでどなにぬねの" and out[i + 1].text != "に" else "なに")
    return out


INFLECTS = ("動詞", "形容詞", "助動詞")


def _phrase(pieces: list[Piece], i: int) -> tuple[int, str]:
    """The longest run of pieces from i that the dictionary lists as one word: (length, form)."""
    first = pieces[i]
    for n in range(min(8, len(pieces) - i), 1, -1):
        run = pieces[i:i + n]
        if any(p.pos in MARKS for p in run):
            continue
        last = run[-1]
        lead = "".join(p.text for p in run[:-1])
        forms = [lead + last.base] if last.pos in INFLECTS else []
        if last.pos != "動詞" or last.text == last.base or first.pos == "接頭辞":
            forms.insert(0, lead + last.text)  # not どうし from どうした
        if first.pos in ("助詞", "助動詞"):
            if found := next((f for f in forms if f in PATTERNS), None):
                return n, found
            continue
        if any(p.text in ("が", "を") for p in run) and first.text not in FIXED or first.text == "何" and run[1].text == "と":
            continue
        asks = first.text in QUESTIONS and first.pos != "動詞" and last.text in ("も", "か", "でも")
        if asks and (lead + last.text in PHRASES or entries(lead + last.text)):
            return n, lead + last.text
        if last.pos == "助詞" and last.text not in ("に", "で"):
            continue  # 今日は is "as for today" far more often than "hello"
        if last.pos == "助動詞" and not (last.base == "だ" and last.text == "に"):
            continue
        if first.pos in ("動詞", "形容詞") and (last.pos != "動詞" or last.base in AFTER_TE and last.text == hiragana(last.text)):
            continue
        if lead + last.text == "うちに" and (i == 0 or pieces[i - 1].pos not in INFLECTS):
            continue  # うちに帰る is about home; 若いうちに is "while"
        if lead + last.base == "ことがある" and pieces[i - 1].base != "た":
            continue  # 行ったことがある is about experience; 聞きたいことがある is just "there is"
        if found := next((f for f in forms if f in PHRASES), None):
            return n, found
        for form in forms:
            if any(e["common"] or e["kanji"][:1] == [form] or n > 2 for e in entries(form)):
                return n, form
    return 1, first.base


def _endings(pieces: list[Piece], j: int, head: Piece) -> tuple[int, list[str]]:
    """Take in the endings that follow a verb or adjective: (next position, what they add)."""
    adds = []
    if head.form.startswith("命令形"):
        adds.append("command")
    elif head.form.startswith("意志推量形"):
        adds.append("let’s, will")
    before = head
    while j < len(pieces):
        p, add = pieces[j], None
        after_te = before.pos == "助詞" and before.text in ("て", "で")
        if after_te and p.base in AFTER_TE and p.pos in ("動詞", "形容詞"):
            add = AFTER_TE[p.base]
        elif after_te and p.text == "も":
            add = "even if"
        elif p.pos == "助詞" and p.sub == "接続助詞" and p.text in ("て", "で", "ば", "ながら", "ちゃ", "じゃ"):
            follows = pieces[j + 1] if j + 1 < len(pieces) else None
            linked = follows and p.text in ("て", "で") and (follows.base in AFTER_TE and follows.pos in ("動詞", "形容詞") or follows.text == "も")
            add = "" if linked else {"ば": "if", "ながら": "while"}.get(p.text, "and (links)")
        elif p.pos == "助詞" and p.text in ("たり", "だり"):
            add = "things like"
        elif adds[-2:] == ["not", "if"] and p.base in ("なる", "いける"):
            adds[-2:] = ["must"]
            if j + 1 < len(pieces) and pieces[j + 1].base in ("ない", "ます"):
                j += 1
                while j + 1 < len(pieces) and pieces[j + 1].pos == "助動詞" and pieces[j].text != "ない":
                    j += 1
            before = pieces[j]
            j += 1
            continue
        elif p.pos in ("形容詞", "接尾辞", "動詞") and p.base in AFTER_STEM and not after_te and before.pos in ("動詞", "形容詞", "助動詞") \
                and before.form.startswith(("連用形", "語幹")):
            add = AFTER_STEM[p.base]
        elif p.pos == "形容詞" and p.base == "ない" and before.form.startswith("連用形"):
            add = "not"
        elif p.pos == "形状詞" and p.sub == "助動詞語幹" and p.text == "そう":
            add = "looks like" if before.form.startswith(("連用形", "語幹")) else "I hear"
        elif p.pos == "助動詞":
            if p.base == "だ" and "助動詞-ダ" in p.kind:
                add = "if" if p.text.startswith("なら") else "probably" if p.text.startswith("だろ") else \
                      "" if p.text in ("な", "に") else "is"
            elif p.base == "です" and p.text.startswith("でしょ"):
                add = "probably"
            elif p.base == "た" and p.form.startswith("仮定形"):
                add = "if, when"
            else:
                add = ENDINGS.get(p.base) or ENDINGS.get(p.norm, "")
            if p.form.startswith("意志推量形") and add not in ("probably", "let’s, will"):
                add = f"{add}, let’s" if add else "let’s, will"
        if add is None:
            break
        if add and add not in adds:
            adds.append(add)
        before = p
        j += 1
    return j, adds


def _word(run: list[Piece], form: str, adds: list[str], counts: bool, quotes: bool, after_te: bool) -> dict:
    """Describe one word. `run` is all its pieces and `form` its dictionary form.

    `counts` means it follows a number, `quotes` that it follows a whole statement,
    `after_te` that it follows て.
    """
    head, text = run[0], "".join(p.text for p in run)
    reading = "".join(p.reading for p in run)
    codes = ("ctr", "suf") if counts else CODES.get(head.pos, ())
    kind = KINDS.get(head.pos, "")
    norm = head.norm if form in (head.base, head.text) else ""
    phrase = norm == ""
    own = PATTERNS.get(form) if head.pos in ("助詞", "助動詞") else None
    if form in PHRASES:
        own, kind = PHRASES[form], "phrase"
    if quotes and text in AFTER_STATEMENT:
        own = AFTER_STATEMENT[text]
    if text == "から" and after_te:
        own = "after (doing)"
    if not own and head.pos == "助詞":
        own = PARTICLES_BY_USE.get((head.text, head.sub)) or PARTICLES.get(head.text)
    if not own and head.pos == "接尾辞":
        own = SUFFIXES.get(head.text)
    if not own and head.pos == "助動詞":
        own = {"だ": "is", "です": "is (polite)", "よう": "like; so that", "みたい": "like, seems"}.get(head.base, ENDINGS.get(head.base))
    entry = None if own and head.pos != "接尾辞" else best_entry(form, codes if not phrase else ("exp", "v", "adv", "n"), norm, reading)
    if head.sub == "固有名詞" and not (entry and entry["common"]):
        entry, kind = None, "name"
        own = "(a name)"
    suru = form.endswith("する") and head.pos == "名詞" and not entry
    if suru:
        entry, codes, kind = best_entry(form[:-2], ("vs", "n"), head.norm, ""), ("vs", "n"), "verb"
    elif phrase and entry:
        codes = tuple(entry["senses"][0]["pos"])
        kind = next((k for c, k in (("v", "verb"), ("adj-i", "adjective"), ("adv", "adverb"), ("exp", "phrase"), ("n", "noun"))
                     if codes[0].startswith(c)), kind)
    senses = [own] if own else _senses(entry, codes)

    base_reading = reading if form == text else ""
    if entry:
        kana = kana_of(entry) + [""]
        if form == text or text.rstrip("なに") == form:
            if reading not in kana and not any(reading == k + text[len(form):] for k in kana):
                reading = kana[0] + text[len(form):] if text.startswith(form) else reading
            base_reading = reading if form == text else kana[0]
        else:
            base_reading = max(kana, key=lambda k: len(_shared(k, reading))) + ("する" if suru else "")
    if form.startswith("日本") and reading.startswith("にっぽん") and "にほん" + base_reading[4:] in kana_of(entry):
        reading, base_reading = "にほん" + reading[4:], "にほん" + base_reading[4:]
    if form in READINGS:
        reading = READINGS[form] + text[len(form):] if text.startswith(form) else reading
        base_reading = READINGS[form]

    if head.pos == "助詞" and text[-1] in "はへ":
        spoken = [reading[:-1] + {"は": "わ", "へ": "え"}[text[-1]]]
    elif reading == "".join(p.reading for p in run):
        spoken = _spaced(run)
    else:
        spoken = [reading]
    return {
        "text": text, "reading": reading, "romaji": " ".join(romaji(s, kind == "verb" and form == text) for s in spoken),
        "base": form, "base_reading": base_reading, "kind": kind, "adds": adds,
        "gloss": own or (short(senses[0]) if senses else ""), "senses": senses, "suru": suru,
        "before": "", "after": "",
    }


def _potential(p: Piece) -> tuple[str, list[str]]:
    """泳げる is 泳ぐ + can, when the dictionary doesn't list it as a verb of its own."""
    ends = dict(zip("えけげせてねべめれ", "うくぐすつぬぶむる"))
    if p.kind.startswith("下一段") and p.base[-2:-1] in ends:
        plain = p.base[:-2] + ends[p.base[-2]]
        if p.base == "行ける" or not entries(p.base) and any(s.startswith("v5") for e in entries(plain) for s in e["senses"][0]["pos"]):
            return plain, ["can"]
    return p.base, []


def _spaced(run: list[Piece]) -> list[str]:
    """The reading in the parts romaji is usually written in: shite iru, kansei shita."""
    parts = [""]
    for before, p in zip([None, *run], run):
        if before and (p.pos == "動詞" and before.pos in ("名詞", "助詞") or p.base == "だ" and before.pos == "名詞"
                       or p.base == "です" or p.pos == "形容詞" and before.pos == "助詞"
                       or p.pos == "助詞" and before.pos in ("名詞", "動詞") and p.sub == "格助詞"):
            parts.append("")
        parts[-1] += p.reading
    return parts


def split(text: str) -> list[dict]:
    """The words of `text` in order. Joining each before + text + after gives `text` back."""
    pieces, words, opening = _pieces(text), [], ""
    i = 0
    while i < len(pieces):
        p = pieces[i]
        if p.pos in MARKS or not re.search(r"\w", p.text):
            if p.sub == "括弧開" or not words:
                opening += p.text
            elif opening:
                opening += p.text
            else:
                words[-1]["after"] += p.text
            i += 1
            continue
        counts = i > 0 and pieces[i - 1].sub == "数詞" and p.sub != "数詞"
        n, form = (1, p.base) if counts else _phrase(pieces, i)
        end, adds = i + n, []
        if n == 1 and p.pos == "接頭辞" and end < len(pieces) and pieces[end].pos == "名詞" and p.text in ("お", "ご", "御"):
            end, form, adds = end + 1, pieces[end].base, ["polite お" if p.text != "ご" else "polite ご"]
        elif n == 1 and p.sub == "数詞":
            while end < len(pieces) and pieces[end].sub == "数詞":
                end += 1
            form = "".join(q.text for q in pieces[i:end])
        if p.pos in ("名詞", "接頭辞") and p.sub != "数詞" and end < len(pieces) and pieces[end].base == "する" and pieces[end].pos == "動詞" \
                and any(q.startswith("vs") for e in entries(form) for s in e["senses"] for q in s["pos"]):
            end, form = end + 1, form + "する"
        last = pieces[end - 1]
        if last.pos in INFLECTS or last.pos == "形状詞":
            end, more = _endings(pieces, end, last)
            adds += more
        # すみません and いらっしゃいませ are greetings first, verbs second.
        for stop in range(end, i + n, -1):
            whole = "".join(q.text for q in pieces[i:stop])
            if any(e["common"] and e["senses"][0]["pos"][0] in ("int", "exp") for e in entries(whole)):
                end, form, adds = stop, whole, []
                break
        if p.pos == "動詞" and n == 1 and form == p.base:
            form, can = _potential(p)
            adds = can + adds
        if len(adds) > 1 and "is" in adds:
            adds.remove("is")
        quotes = i > 0 and (pieces[i - 1].pos in INFLECTS or pieces[i - 1].sub == "括弧閉")
        after_te = i > 0 and pieces[i - 1].pos == "助詞" and pieces[i - 1].text in ("て", "で") and pieces[i - 1].sub == "接続助詞"
        word = _word(pieces[i:end], form, adds, counts, quotes, after_te)
        word["before"], opening = opening, ""
        words.append(word)
        i = end
    if opening:
        if words:
            words[-1]["after"] += opening
        else:  # nothing but punctuation
            return []
    return words


POLITE = re.compile(r"(です|でした|でしょう|ます|ました|ません|ましょう|ください|下さい|ませ)$")


def ending(text: str) -> str:
    """How the sentences in `text` end: "polite" (です, ます), "plain" (食べた, だ), or "" if
    they differ or don't settle it."""
    found = {_ending(s) for s in re.split(r"[。！？!?\n]+", text) if re.search(r"\w", s)}
    return found.pop() if len(found) == 1 else ""


def _ending(sentence: str) -> str:
    words = split(sentence)
    while words and words[-1]["kind"] == "particle" and not POLITE.search(words[-1]["text"]):
        words.pop()
    if not words or words[-1]["text"].endswith("なさい"):  # ごめんなさい is polite, 行きなさい is an order
        return ""
    last = words[-1]
    if POLITE.search(last["text"]):
        return "polite"
    plain = last["kind"] in ("verb", "adjective", "phrase") or last["text"].endswith(("だ", "だろ", "だった"))
    return "plain" if plain else ""
