"""Split Japanese into words with readings and meanings, on this computer.

Sudachi finds the pieces, JMdict gives the meanings, and the rules here put a verb
back together with its endings, the way a learner meets it.
"""
import re

from app.counting import COUNTERS, NUMBER, THINGS, count_text, meaning, nth, read_about, read_number, value
from app.dictionary import KANJI, entries, kana_of
from app.kana import hiragana, romaji
from app.meanings import EXPRESSIONS, LIGHT, MEANINGS, OPENING, PAIRS, WHOLE, WITH_DO
from app.reading import MARKS, NOT_WORDS, READINGS, SOME, Piece, pieces as _pieces

KINDS = {"名詞": "noun", "代名詞": "pronoun", "動詞": "verb", "形容詞": "adjective", "形状詞": "na-adjective",
         "副詞": "adverb", "助詞": "particle", "助動詞": "ending", "連体詞": "goes before a noun",
         "接続詞": "linking word", "感動詞": "expression", "接頭辞": "prefix", "接尾辞": "suffix"}
# JMdict's codes for each kind of word.
CODES = {"名詞": ("n", "vs", "adv", "num", "ctr", "adj-no", "adj-na", "int", "exp", "aux"), "代名詞": ("pn",), "動詞": ("v",), "形容詞": ("adj-i",),
         "形状詞": ("adj-na",), "副詞": ("adv",), "連体詞": ("adj-pn", "adj-f"), "接続詞": ("conj",),
         "感動詞": ("int",), "接頭辞": ("pref",), "接尾辞": ("suf", "ctr"), "助詞": ("prt", "conj"), "助動詞": ("aux", "cop")}
CRUDE = {"vulg", "X"}  # JMdict's marks for meanings to leave out when there are others

SPANS = ("時間", "分", "分間", "秒", "日", "日間", "年", "年間", "週間", "か月", "ヶ月", "ケ月", "カ月", "ヵ月", "箇月")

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
    "といける": "must (with “not”)", "とだめ": "must (with “not”)", "のため": "because of, for", "のために": "for, because of", "ではない": "is not", "じゃない": "is not", "でもない": "is not (that) either", "ではある": "is", "じゃある": "is", "そうだ": "I hear; they say", "そうです": "I hear; they say",
}
AFTER_STATEMENT = {"と": "that (what is said or thought)", "が": "but"}
# After a verb と is "when, if" (夜になると寒い), unless one of these comes next (行くと言った).
SAYING = set("""思う おもう 思える 思われる 言う いう 言える 考える かんがえる 聞く きく 聞こえる 書く 答える 返事 感じる 信じる 呼ぶ 伝える 話す 知る 分かる わかる 決める 決まる 決心
約束 評判 噂 うわさ 心配 期待 頼む 願う 祈る 叫ぶ 主張 発表 報告 説明 予想 疑う 認める 誓う 教える 勘違い 誤解 見える 見る みる 申す おっしゃる 述べる 断る 判断 指摘 批判 提案 示す
習う 学ぶ 勧める すすめる 確信 考え 噂する 注意 命令 命じる 宣言 予測 推測 想像 実感 後悔 反省 自慢 褒める 怒る 笑う 喜ぶ 驚く つぶやく ささやく 怒鳴る""".split())
# Phrases whose dictionary meaning would mislead, or that JMdict lists only as rare.
PHRASES = {
    "うちに": "while", "ことがある": "have done before", "ことがない": "have never (done)", "ように": "so that; like", "ことができる": "can do", "ことにする": "decide to",
    "ことになる": "it is decided that", "ほうがいい": "had better, should", "方がいい": "had better, should",
    "いくつか": "several, some", "この方": "this person (polite)", "二度と": "never again (with “not”)", "一か八か": "all or nothing",
    "しょうがない": "it can’t be helped", "しようがない": "it can’t be helped",
}
# が and を inside a phrase are worth seeing on their own, except in these.
FIXED = ("こと", "気", "仕方", "しかた", "しょう", "しよう", "ほう", "方")
# With も or か after them these become words of their own: いつも always, 誰か someone.
QUESTIONS = ("いつ", "誰", "だれ", "何", "なに", "なん", "何で", "なんで", "どこ", "どれ", "どちら", "どっち", "どう", "いくら", "いくつ", "いく")
# What an ending adds to the word before it.
ENDINGS = {
    "ない": "not", "ぬ": "not", "ん": "not", "た": "past", "だ": "past", "ます": "polite", "です": "polite", "れる": "passive or can",
    "られる": "passive or can", "せる": "make or let", "させる": "make or let", "たい": "want to", "たがる": "wants to",
    "ちゃう": "end up, completely", "じゃう": "end up, completely", "てる": "ongoing", "でる": "ongoing", "とく": "do ahead",
    "う": "let’s, will", "よう": "let’s, will", "まい": "will not", "らしい": "apparently", "べし": "should", "なり": "is", "ず": "without doing",
}
# Longer endings that mean one thing together. ませ among them makes the word polite.
NO = "(?:ない|ません)"
TOGETHER = [(re.compile(pattern), add) for pattern, add in (
    (f"(?:なければ|なけりゃ|なくては|なくちゃ|なきゃ|ないと)(?:(?:なら|なり|いけ){NO}|だめ|駄目|ダメ)", "must"),
    ("(?:なくちゃ|なきゃ|なけりゃ)(?=$|[。、！!？?]|[よねな][。！!]?$)|ないと(?=$|[。！!？?]|[よねな][。！!]?$)", "must"),
    (f"なくても?(?:いい|よい|良い|大丈夫|(?:構|かま)[わい]{NO})", "don’t have to"),
    (f"(?:[てで]は|ちゃ|じゃ)(?:(?:なら|なり|いけ){NO}|だめ|駄目|ダメ)", "must not"),
    (f"[てで]も(?:いい|よい|良い|大丈夫|(?:構|かま)[わい]{NO})", "may; it’s OK to"))]
# With these ている is what is so now, not something going on: 結婚している is "is married".
STATES = set("""結婚する 離婚する 婚約する 卒業する 死ぬ 亡くなる 知る 着る 履く はく かぶる 被る 住む すむ 持つ もつ 開く 閉まる 止まる とまる 付く つく 消える 落ちる 壊れる 割れる 汚れる 疲れる 太る 痩せる やせる 似る 空く すく 混む 込む
乾く 濡れる 晴れる 曇る 立つ 座る すわる 着く 来る くる 行く いく 帰る 入る はいる 出る でる 集まる 残る 変わる 決まる 終わる 始まる 慣れる なれる 覚える 忘れる 困る 咲く 枯れる 曲がる 折れる 切れる 破れる 倒れる 違う ちがう 優れる 起きる
なる できる 出来る 遅れる 間違う 生まれる 腐る 溜まる たまる 貯まる 詰まる 揃う 並ぶ 乗る 載る 育つ 増える 減る 溶ける 凍る 冷える 焼ける 沸く 揃える 含む 属する 所属する 関係する 緊張する 興奮する 安心する 満足する 故障する 欠席する 出席する 入院する
通う 勤める 愛する 離れる 隠れる 外れる 抜ける 剥がれる はずれる ぬれる こわれる われる しまる あく 空ける 向く 面する 尖る 充実する 乾燥する 混雑する 完成する 予定する 到着する 閉じる 流行る はやる 流行する""".split())
AFTER_TE = {
    "いる": "ongoing", "ある": "has been done", "おく": "do ahead", "しまう": "end up, completely", "みる": "try",
    "くる": "come to, start to", "いく": "go on", "くれる": "do for me", "もらう": "have someone do", "あげる": "do for someone",
    "くださる": "please", "いただく": "have someone do (humble)", "ほしい": "want someone to", "いただける": "could you",
    "もらえる": "could you", "おる": "ongoing (humble)", "いらっしゃる": "ongoing (respectful)", "やる": "do for someone",
}
# て + くる and て + いく after a verb that acts on something (買ってくる) or goes somewhere (走ってくる).
COME_GO = {("くる", "act"): "and come back", ("いく", "act"): "and go; go on", ("くる", "move"): "toward here", ("いく", "move"): "away from here"}
MOVES = set("帰る 走る 歩く 飛ぶ 泳ぐ 登る 上る 下りる 降りる 乗る 渡る 戻る 入る 出る 寄る 逃げる 集まる 近づく 通る 落ちる 流れる 移る 進む 向かう 去る".split())
AFTER_STEM = {"すぎる": "too much", "過ぎる": "too much", "始める": "start to", "はじめる": "start to", "終わる": "finish",
              "続ける": "keep on", "出す": "suddenly start", "やすい": "easy to", "にくい": "hard to", "づらい": "hard to",
              "方": "way of", "合う": "each other"}
SUFFIXES = {"さん": "Mr, Ms (polite)", "ちゃん": "(affectionate)", "くん": "(familiar, often for boys)", "君": "(familiar, often for boys)",
            "後": "later, after", "様": "(very respectful)", "さま": "(very respectful)", "達": "(plural)", "たち": "(plural)", "ら": "(plural)"}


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
            stem = max((len(_shared(reading, k)) for k in kana_of(e)), default=0)
            points += 5 * stem / len(reading) + 6 * (reading in kana_of(e))
        if kana_only:
            points += (4 if e["common"] else 1) * (not e["kanji"] or "uk" in first["misc"])
        elif form == (e["kanji"] or [""])[0]:
            points += 2
        return points - 6 * bool({"arch", "obs", "rare"} & set(first["misc"]))

    found = [e for e in entries(form) if e["senses"] and not CRUDE & set(e["senses"][0]["misc"])] or \
            [e for e in entries(form) if e["senses"]]
    return max(found, key=score) if found else None


def _shared(a: str, b: str) -> str:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return a[:n]


def _senses(entry: dict | None, codes: tuple, kana_only: bool = False) -> list[str]:
    """Meanings that fit the kind of word first, each as one short line. A word written without its
    kanji has first the meanings that are usually written so: あげる is "to give", 上げる "to raise"."""
    if not entry:
        return []
    clean = [s for s in entry["senses"] if not CRUDE & set(s["misc"])] or entry["senses"]
    ordered = sorted(clean, key=lambda s: (not _fits(s, codes), kana_only and "uk" not in s["misc"]))
    return ["; ".join(s["gloss"][:4]) for s in ordered][:5]


def _american(gloss: str) -> str:
    """One spelling for words JMdict gives in two: "color; colour"."""
    for british, ours in (("our\\b", "or"), ("our(?=(s|ed|ing|ite|ful|hood)\\b)", "or"), ("(?<=[bt])re\\b", "er"), ("(?<=[a-z]{3})is(?=(e|ed|es|ing|ation)\\b)", "iz"),
                          ("programme", "program"), ("grey", "gray"), ("defence", "defense"), ("é", "e")):
        if british != "our\\b" or not re.search(r"\b(our|your|four|hour|tour|pour|sour|flour|detour|contour)\b", gloss):
            gloss = re.sub(british, ours, gloss)
    return gloss


def short(sense: str) -> str:
    """The first meaning or two, without the bracketed remarks."""
    while (shorter := re.sub(r"\s*\((?!not\)|much\))[^()]*\)\s*", " ", sense)) != sense:
        sense = shorter
    found = {}
    for part in filter(None, map(str.strip, sense.split("; "))):
        if (key := _american(part)) not in found or part == key:
            found[key] = part
    parts = list(found.values()) or [sense]
    return "; ".join(parts[:2]) if len("; ".join(parts[:2])) <= 24 else parts[0]


INFLECTS = ("動詞", "形容詞", "助動詞")


def _expression(pieces: list[Piece], i: int) -> int:
    """How many pieces from i on make up an everyday expression, such as ごめんなさい or 実は."""
    opens = i == 0 or pieces[i - 1].pos in MARKS
    for n in range(min(8, len(pieces) - i), 0, -1):
        text, after = "".join(p.text for p in pieces[i:i + n]), pieces[i + n] if i + n < len(pieces) else None
        if text not in EXPRESSIONS or not opens and (text in OPENING | WHOLE or pieces[i].pos in ("助詞", "助動詞")):  # not はい in はいます
            continue
        if text in WHOLE and after and after.pos not in MARKS and after.sub != "終助詞":
            continue
        if text == "どうして" and after and after.base in AFTER_TE or text == "実は" and pieces[i].reading != "じつ":
            continue
        return n
    return 0


# Expressions in the dictionary that are far more often just the verb: 宿題をやった, 店が閉まった, 嘘をついている.
JUST_VERBS = set("やった しまった 仕舞った ついている 付いている ついてる 付いてる まとまった 纏まった いらして 行けない 行けません いけません 断らず ことわらず".split())


def _greeting(text: str) -> bool:
    if text in JUST_VERBS:
        return False
    return any(e["common"] and e["senses"] and e["senses"][0]["pos"][0] in ("int", "exp") for e in entries(text))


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
        forms = [f for f in forms if f not in NOT_WORDS]
        if first.pos == "感動詞" and _greeting(lead + last.text):
            return n, lead + last.text  # ありがとうございます
        if first.pos in ("助詞", "助動詞"):
            if found := next((f for f in forms if f in PATTERNS), None):
                return n, found
            continue
        if any(p.text in ("が", "を") for p in run) and first.text not in FIXED or first.text == "何" and run[1].text == "と" and lead + last.text != "何とか":
            continue
        asks = first.text in QUESTIONS and first.pos != "動詞" and last.text in ("も", "か", "でも")
        if asks and (lead + last.text in PHRASES or entries(lead + last.text)):
            return n, lead + last.text
        if last.pos == "助詞" and last.text not in ("に", "で") and lead + last.text not in PHRASES:
            continue  # 今日は is "as for today" far more often than "hello"
        if last.pos == "助動詞" and not (last.base == "だ" and last.text == "に"):
            continue
        if first.pos == "動詞" and last.pos == "名詞" and entries(lead + last.text) and (n == 2 and first.form.startswith("連用形") or run[1].base == "ず"):
            return n, lead + last.text  # 消しゴム, 食わず嫌い
        if first.pos in ("動詞", "形容詞") and (last.pos != "動詞" or last.base in AFTER_TE and last.base not in ("いく", "くる") and last.text == hiragana(last.text)):
            continue
        if first.text in ("この", "その", "あの") and (last.text == "方" and last.reading == "ほう" or last.text == "通り" and i + n < len(pieces) and pieces[i + n].text in ("は", "が", "を", "の", "も")):
            continue  # この方が速い, この通りは広い
        if lead + last.text == "うちに" and (i == 0 or pieces[i - 1].pos not in INFLECTS):
            continue  # うちに帰る is about home; 若いうちに is "while"
        if lead + last.text == "時に" and i > 0:
            continue  # 暇な時に is "at a time when", not "by the way"
        if lead + last.base in ("ことがある", "ことがない") and pieces[i - 1].base != "た":
            continue  # 行ったことがある is about experience; 聞きたいことがある is just "there is"
        if lead + last.base in ("ほうがいい", "方がいい") and (i == 0 or pieces[i - 1].pos not in INFLECTS):
            continue  # 行ったほうがいい is advice; こっちのほうがいい compares
        if found := next((f for f in forms if f in PHRASES), None):
            return n, found
        for form in forms:
            if any(e["common"] or e["kanji"][:1] == [form] or n > 2 or first.pos == "副詞" == last.pos or first.text in ("お", "ご") and last.pos == "動詞"
                   for e in entries(form)):
                return n, form
    return 1, first.base


def _together(pieces: list[Piece], j: int) -> tuple[int, str] | None:
    """なければならない, てもいい and their like at j: (how many pieces, what they add)."""
    rest = "".join(p.text for p in pieces[j:])
    for pattern, add in TOGETHER:
        if found := pattern.match(rest):
            size, text = 0, ""
            while len(text) < found.end():
                text += pieces[j + size].text
                size += 1
            if len(text) == found.end():
                return size, add
    return None


def _endings(pieces: list[Piece], j: int, head: Piece, form: str) -> tuple[int, list[str]]:
    """Take in the endings that follow a verb or adjective: (next position, what they add).
    `form` is the dictionary form of the whole word, such as 結婚する where head is する."""
    adds = []
    if head.form == "仮定形-融合":
        adds.append("if")  # なきゃ, すりゃ
    if head.form.startswith("命令形"):
        adds.append("command")
    elif head.form.startswith("意志推量形") and head.base not in ("だ", "です"):
        adds.append("let’s, will")
    before = head
    while j < len(pieces):
        p, add = pieces[j], None
        after_te = before.pos == "助詞" and before.text in ("て", "で")
        if whole := _together(pieces, j):
            size, meant = whole
            adds += [a for a in (meant, "polite" * ("ませ" in "".join(q.text for q in pieces[j:j + size]))) if a and a not in adds]
            j += size
            before = pieces[j - 1]
            continue
        if after_te and p.base in AFTER_TE and p.pos in ("動詞", "形容詞"):
            add = AFTER_TE[p.base]
            if p.base == "いる" and not adds and (head.base in STATES or form in STATES):
                add = "in that state"
            if p.base in ("くる", "いく") and len(adds) == 0:
                add = COME_GO.get((p.base, "move" if head.base in MOVES else "act" if _acts(head.base) else ""), add)
        elif after_te and p.text == "も":
            add = "even if"
        elif p.pos == "助詞" and p.sub == "接続助詞" and p.text in ("て", "で", "ば", "ながら", "ちゃ", "じゃ"):
            follows = pieces[j + 1] if j + 1 < len(pieces) else None
            linked = follows and p.text in ("て", "で") and (follows.base in AFTER_TE and follows.pos in ("動詞", "形容詞") or follows.text == "も")
            add = "" if linked else {"ば": "if", "ながら": "while"}.get(p.text, "and (links)")
            if add and p.text == "で" and before.text == "ない" and adds[-1:] == ["not"]:  # 食べないで寝る, 見ないで!
                adds.pop()
                add = "without doing" if follows and (follows.pos not in MARKS or follows.text in "、，") and follows.sub != "終助詞" else "please don’t"
        elif p.pos == "助詞" and p.text in ("たり", "だり"):
            add = "things like"
        elif p.pos in ("形容詞", "接尾辞", "動詞") and p.base in AFTER_STEM and not after_te and before.pos in ("動詞", "形容詞", "助動詞") \
                and before.form.startswith(("連用形", "語幹")):
            add = AFTER_STEM[p.base]
        elif p.pos == "形容詞" and p.base == "ない" and before.form.startswith("連用形"):
            add = "not"
        elif p.pos == "形状詞" and p.sub == "助動詞語幹" and p.text == "そう":
            add = "looks like" if before.form.startswith(("連用形", "語幹")) or before.pos == "形状詞" else "I hear"
        elif p.pos == "助動詞":
            if p.text == "じゃ" and p.base == "だ" and before.pos != "形状詞":
                break  # いいじゃない is "isn't it good?"
            if p.base == "だ" and "助動詞-ダ" in p.kind:
                add = "if" if p.text.startswith("なら") else "probably" if p.text.startswith("だろ") else \
                      "" if p.text in ("な", "に") else "is"
            elif p.base == "です" and p.text.startswith("でしょ"):
                add = "probably"
            elif p.base == "た" and p.form.startswith("仮定形"):
                add = "if, when"
            else:
                add = ENDINGS.get(p.base) or ENDINGS.get(p.norm, "")
            if p.text == "ず" and j + 1 < len(pieces) and pieces[j + 1].text == "に":
                j += 1
            if p.form == "仮定形-融合":
                adds, add = [*adds, *[add] * bool(add)], "if"
            if p.form.startswith("意志推量形") and add not in ("probably", "let’s, will"):
                add = f"{add}, let’s" if add else "let’s, will"
        if add is None:
            break
        if add and add not in adds:
            adds.append(add)
        before = p
        j += 1
    return j, adds


def _acts(base: str) -> bool:
    """Is this a verb that does something to something, such as 買う?"""
    entry = best_entry(base, ("v",))
    return bool(entry) and "vt" in entry["senses"][0]["pos"]


def _word(run: list[Piece], form: str, adds: list[str], counts: bool, quotes: bool, after_te: bool) -> dict:
    """Describe one word. `run` is all its pieces and `form` its dictionary form.

    `counts` means it follows a number, `quotes` that it follows a whole statement,
    `after_te` that it follows て.
    """
    head, text = run[0], "".join(p.text for p in run)
    if head.pos == "接頭辞" and len(run) > 1 and form == run[1].base and run[1].pos != "名詞":
        head = run[1]  # お待ちください is about 待つ
    reading = "".join(p.reading for p in run)
    codes = ("ctr", "suf") if counts else CODES.get(head.pos, ())
    kind = KINDS.get(head.pos, "")
    norm = head.norm if form in (head.base, head.text) else ""
    phrase = norm == ""
    own = PATTERNS.get(form) if head.pos in ("助詞", "助動詞") else None
    if form in PHRASES or form == text and form in EXPRESSIONS:
        own, kind = PHRASES.get(form) or EXPRESSIONS[form], "phrase" if len(run) > 1 else kind
    if text in ("ください", "下さい"):
        own = "please (give me)"
    if quotes and text in AFTER_STATEMENT:
        own = AFTER_STATEMENT[text]
    if text == "から" and after_te:
        own = "after (doing)"
    if text == "とは" and quotes:
        own = "that (with emphasis)"
    if form == "じゃない" and quotes:  # いいじゃない
        own = "isn’t it?"
    if head.pos == "助動詞" and head.base in ("だ", "です") and head.form.startswith("意志推量形"):
        own = "probably"
    if not own and head.pos == "助詞":
        own = PARTICLES_BY_USE.get((head.text, head.sub)) or PARTICLES.get(head.text)
    if not own and head.pos == "接尾辞":
        own = SUFFIXES.get(head.text)
    if not own and head.pos == "助動詞":
        own = {"だ": "is", "です": "is (polite)", "よう": "like; so that", "みたい": "like, seems"}.get(head.base, ENDINGS.get(head.base))
    entry = None if own and head.pos != "接尾辞" else best_entry(form, codes if not phrase else ("exp", "int", "v", "adv", "n"), norm, reading)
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
    senses = [own] if own else _senses(entry, codes, head.pos == "動詞" and not KANJI.search(form))

    base_reading = reading if form == text else form if re.fullmatch("[ぁ-ゖー]+", form) else ""
    if kana := [k + "する" * suru for k in kana_of(entry)]:
        if form in (text, text.rstrip("なに")):
            ending = text[len(form):]
            if not any(reading == k + ending for k in kana):
                reading = kana[0] + ending
            base_reading = reading.removesuffix(ending)
        else:
            spoken = reading[len(run[0].reading):] if head is not run[0] else reading
            base_reading = max(kana, key=lambda k: len(_shared(k, spoken)))
    if form in READINGS:
        base_reading = READINGS[form]
        reading = base_reading if form == text else reading

    gloss = own or (short(senses[0]) if senses else "")
    if not own and not counts:
        noun = form.removesuffix("する")
        known = WITH_DO.get(noun) if noun != form else MEANINGS.get(f"{form}/{base_reading}") or MEANINGS.get(form)
        if suru and not known:
            known = f"to do ({gloss})"
        if known:
            gloss, senses = known, [known] + [s for s in senses if s != known]

    if head.pos == "助詞" and text[-1] in "はへ":
        spoken = [reading[:-1] + {"は": "わ", "へ": "え"}[text[-1]]]
    elif reading == "".join(p.reading for p in run):
        spoken = _spaced(run)
    else:
        spoken = [reading]
    return {
        "text": text, "reading": reading,
        "romaji": " ".join(romaji(s, kind == "verb" and form == text and j == len(spoken)) for j, s in enumerate(spoken, 1)),
        "base": form, "base_reading": base_reading, "kind": kind, "adds": adds,
        "gloss": gloss, "senses": senses, "suru": suru,
        "before": "", "after": "", "others": _others(form, reading, base_reading, codes) if entry and entry["common"] else [],
    }


def _others(form: str, reading: str, base_reading: str, codes: tuple) -> list[dict]:
    """The words that are written the same but read another way, such as つらい for 辛い (からい),
    for when the AI can tell that one of them is meant."""
    if not re.search(r"[\u3400-\u9fff]", form):
        return []
    tail = re.search("[ぁ-ゖ]*$", form)[0]
    stem = base_reading.removesuffix(tail)
    found = {}
    for entry in entries(form):
        if not entry["common"] or not entry["senses"] or base_reading in kana_of(entry):
            continue
        kana = kana_of(entry)[0]
        if kana.endswith(tail) and stem in reading:
            new = reading.replace(stem, kana.removesuffix(tail), 1)
            senses = _senses(entry, codes)
            found.setdefault(new, {"reading": new, "romaji": romaji(new, False), "base_reading": kana, "senses": senses, "gloss": short(senses[0])})
    return list(found.values())


def _counted(pieces: list[Piece], i: int, words: list[dict]) -> tuple[int, dict | None]:
    """A number with its counter as one word: (how many pieces, the word). `words` are the ones before it."""
    def text_at(j, k=None):
        return "".join(p.text for p in pieces[j:k or j + 1])

    begin, last = i, words[-1]["text"] if words else ""
    if text_at(i) == "第":
        i += 1
    if i == len(pieces):
        return 0, None
    some = SOME.fullmatch(pieces[i].text)
    end = i + 1
    while not some and end < len(pieces) and pieces[end].sub == "数詞" and not SOME.fullmatch(pieces[end].text):
        end += 1
    number = text_at(i, end)
    if not some and not NUMBER.fullmatch(number) or number in ("万", "億", "兆"):  # 万年, 万歳
        return 0, None
    n = None if some else value(number)
    low = None  # 二、三日 and 二三日 are "2 or 3 days"
    if n and n < 9 and text_at(end) in ("、", "，") and NUMBER.fullmatch(text_at(end + 1)) and value(text_at(end + 1)) == n + 1 and text_at(end + 2) in COUNTERS:
        low, end = n, end + 2
    elif re.fullmatch("[一二三四五六七八九]{2}", number) and n % 10 == n // 10 + 1:
        low = n // 10
    counter, stop = "", end
    for size in (3, 2, 1):
        if end + size <= len(pieces) and (text_at(end, end + size) in COUNTERS or text_at(end, end + size) == "つ" and n and n < 10):
            counter, stop = text_at(end, end + size), end + size
            break
    if text_at(end) in (":", "：") and re.fullmatch("[0-5０-５][0-9０-９]", text_at(end + 1)) and n is not None and n < 25:  # 3:30
        minutes = value(text_at(end + 1))
        reading = count_text(number, "時") + (count_text(str(minutes), "分") if minutes else "")
        return end + 2 - begin, _number(text_at(begin, end + 2), reading, f"{n}:{minutes:02}", [])
    if number == "一" and counter == "番" or low and not counter or not counter and (some or not re.search("[0-9０-９]", number)):
        return 0, None
    share = counter == "分" and text_at(stop) == "の" and pieces[stop + 1:stop + 2] and pieces[stop + 1].sub == "数詞"
    if low:
        reading, gloss = read_about(low, counter), f"{low} or {counter == '日' and f'{low + 1} days' or meaning(str(low + 1), counter)}"
    else:
        reading = THINGS[n - 1] if counter == "つ" else count_text(number, counter, share)
        gloss = "part (of a fraction)" if share else f"{n} thing{'s' * (n != 1)}" if counter == "つ" else meaning(number, counter)
    if counter == "日" and n == 1 and last.endswith("月"):
        reading, gloss = "ついたち", "1st of the month"
    elif counter == "組" and last.endswith("年") and n:
        reading, gloss = read_number(n) + "くみ", f"class {n}"
    elif counter == "年" and n and (last in ("令和", "平成", "昭和", "大正", "明治") or text_at(stop + 1) == "組"):
        gloss = f"year {n}"
    elif number + counter == "一時" and pieces[stop:stop + 1] and pieces[stop].pos in ("名詞", "動詞", "接尾辞") and pieces[stop].sub != "数詞" \
            and pieces[stop].text not in ("半", "頃", "ごろ", "過ぎ", "すぎ", "前", "間", "集合", "開始", "発", "着") and not last.endswith(("午前", "午後", "もう", "今", "昼", "夜")):
        gloss = "for a time"
    after, one = text_at(stop), (COUNTERS[counter][2] if counter in COUNTERS else "").split(";")[0]
    if after == "目" and counter and not low:
        thing = {"つ": "", "日": "day", "時間": "hour, class"}.get(counter, one)
        stop, reading, gloss = stop + 1, reading + "め", f"{nth(n) if n else 'which'} {thing}".strip()
    elif after == "分" and counter in ("人", "日", "年", "週間", "回", "食", "か月", "ヶ月"):
        gloss = f"for {gloss}" if counter == "人" else "worth " + (f"{n} day{'s' * (n != 1)}" if counter == "日" and n else gloss)
        stop, reading = stop + 1, reading + "ぶん"
    elif after == "組" and counter == "人":
        stop, reading, gloss = stop + 1, reading + "ぐみ", f"group of {n}" if n else "group of how many"
    if begin < i:
        reading, gloss = "だい" + reading, gloss if counter and n else f"number {n}"
    text = text_at(begin, stop)
    listed = [e for e in entries(text) if e["common"] and reading in kana_of(e)] if not share else []
    senses = _senses(listed[0], ("n", "adv", "ctr")) if listed else []
    if senses and counter not in ("時", "分", "円", "日", "年") and gloss != "for a time":
        gloss = short(senses[0])
    return stop - begin, _number(text, reading, gloss, senses)


def _number(text: str, reading: str, gloss: str, senses: list[str]) -> dict:
    return {"text": text, "reading": reading, "romaji": romaji(reading, False), "base": text, "base_reading": reading, "kind": "number",
            "adds": [], "gloss": gloss, "senses": senses or [gloss] * bool(gloss), "suru": False, "before": "", "after": "", "others": []}


def _honorific(pieces: list[Piece], i: int) -> tuple[int, str] | None:
    """お待ちください, お待ちになる, お待ちする: a verb after お is one word with what follows it."""
    run = pieces[i:i + 3]
    if len(run) < 2 or run[0].pos != "動詞" or not run[0].form.startswith("連用形"):
        return None
    if run[1].base in ("くださる", "下さる"):
        return 2, "please (polite)"
    if run[1].base in ("する", "いたす", "致す"):
        return 2, "I do for you (humble)"
    if len(run) == 3 and run[1].text == "に" and run[2].base == "なる":
        return 3, "respectful"
    return None


def _with_noun(words: list[dict], verb: dict) -> str:
    """What a verb means with the noun before it: 風邪を引く is "to catch (a cold)", not "to pull"."""
    if len(words) < 2 or words[-1]["text"] not in ("を", "が", "に") or words[-1]["after"] or verb["kind"] not in ("verb", "adjective"):
        return ""
    for noun in dict.fromkeys((words[-2]["text"], words[-2]["base"])):
        phrase = noun + words[-1]["text"] + verb["base"]
        if phrase in PAIRS:
            return PAIRS[phrase]
        if verb["base"] in LIGHT:
            for entry in entries(phrase):
                return short(entry["senses"][0]["gloss"][0])
    return ""


def _said(pieces: list[Piece], i: int) -> bool:
    """Does the と at i, after a whole statement, mark what is said or thought, and not "when, if"?"""
    before = pieces[i - 1]
    if before.sub == "括弧閉" or before.base in ("た", "だろう", "う", "よう", "たい") or before.form.startswith(("意志", "命令")):
        return True
    for p in pieces[i + 1:]:
        if {p.base, p.text} & SAYING:
            return True
        if p.pos in ("動詞", "形容詞") or p.text in "。！？!?\n":
            return False
    return False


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
        if p.text == "そう" and p.sub == "助動詞語幹" and p.pos == "名詞" and i:
            p = pieces[i] = p._replace(pos="助動詞")  # 雨だそうだ "I hear", not そうだ "that's right"
        elif p.pos == "名詞" and i + 1 < len(pieces) and pieces[i + 1].base in ("だ", "です") and pieces[i + 1].pos == "助動詞" \
                and any("adj-na" in e["senses"][0]["pos"] for e in entries(p.base) if e["senses"] and e["common"]):
            p = pieces[i] = p._replace(pos="形状詞")  # 変な, 元気です
        if size := _expression(pieces, i):
            text = "".join(q.text for q in pieces[i:i + size])
            words.append(_word(pieces[i:i + size], text, [], False, False, False) | {"before": opening})
            opening = ""
            i += size
            continue
        if p.pos in ("形容詞", "形状詞") and i + 1 < len(pieces) and pieces[i + 1].text == "さ" and pieces[i + 1].pos == "接尾辞":  # 大きさ
            text = p.text + "さ"
            words.append(_word([p._replace(pos="名詞"), pieces[i + 1]], text if entries(text) else p.base, [] if entries(text) else ["-ness"], False, False, False)
                         | {"before": opening})
            opening = ""
            i += 2
            continue
        counts = i > 0 and pieces[i - 1].sub == "数詞" and p.sub != "数詞"
        n, form = (1, p.base) if counts else _phrase(pieces, i)
        if p.sub == "数詞" or p.text == "第" or SOME.fullmatch(p.text):
            size, word = _counted(pieces, i, words)
            if word and (size >= n or n == size + 1 and pieces[i + size - 1].text == "時" and pieces[i + size].text == "に"):  # but 一日中 stays whole
                word["before"], opening = opening, ""
                words.append(word)
                i += size
                continue
        if p.text == "後" and words and words[-1]["kind"] == "number" and words[-1]["text"].endswith(SPANS):
            p = pieces[i] = p._replace(reading="ご", pos="接尾辞")
            n, form = 1, "後"
        time = words[-1]["text"] if words and words[-1]["kind"] == "number" and not words[-1]["after"] else ""
        end, adds = i + n, []
        if n == 1 and p.pos == "接頭辞" and end < len(pieces) and pieces[end].pos in ("名詞", "形容詞", "形状詞") and p.text in ("お", "ご", "御"):
            end, form, adds = end + 1, pieces[end].base, ["polite お" if p.text != "ご" else "polite ご"]
        elif n == 1 and p.sub == "数詞":
            while end < len(pieces) and pieces[end].sub == "数詞":
                end += 1
            form = "".join(q.text for q in pieces[i:end])
        if n == 1 and p.text in ("お", "ご", "御") and (more := _honorific(pieces, end)):
            end, form, adds = end + more[0], pieces[end].base, [more[1]]
        elif (p.pos in ("名詞", "接頭辞") or form in WITH_DO) and (p.sub != "数詞" or n > 1) and end < len(pieces) and pieces[end].base == "する" and pieces[end].pos == "動詞" \
                and any(q.startswith("vs") for e in entries(form) for s in e["senses"] for q in s["pos"]):
            end, form = end + 1, form + "する"
        last = pieces[end - 1]
        if last.pos in INFLECTS or last.pos == "形状詞":
            end, more = _endings(pieces, end, last, form)
            adds += [a for a in more if a != "command" or last.base not in ("くださる", "下さる")]
        # すみません and いらっしゃいませ are greetings first, verbs second.
        for stop in range(end, i + n, -1) if form not in PATTERNS else ():
            whole = "".join(q.text for q in pieces[i:stop])
            if _greeting(whole):
                end, form, adds = stop, whole, []
                break
        if p.pos == "動詞" and n == 1 and form == p.base:
            form, can = _potential(p)
            adds = can + adds
        if form == "かもしれる" and "not" in adds:
            adds.remove("not")
        if form in ("ではある", "じゃある") and "not" in adds:  # ではありません
            adds.remove("not")
            form = form[:2] + "ない"
        if len(adds) > 1 and "is" in adds:
            adds.remove("is")
        quotes = i > 0 and (pieces[i - 1].pos in INFLECTS or pieces[i - 1].sub == "括弧閉") and (p.text != "と" or _said(pieces, i)) \
            or p.text == "と" and pieces[i + 1:i + 2] and pieces[i + 1].base in ("言う", "いう", "申す", "呼ぶ", "おっしゃる", "書く", "思う")
        after_te = i > 0 and pieces[i - 1].pos == "助詞" and pieces[i - 1].text in ("て", "で") and pieces[i - 1].sub == "接続助詞"
        word = _word(pieces[i:end], form, adds, counts, quotes, after_te)
        if word["text"] == "半" and time.endswith(("時", *SPANS)):
            word["gloss"] = "half past" if time.endswith("時") else "and a half"
        elif word["text"] == "前" and time.endswith(("時", *SPANS)):
            word["gloss"] = "before, ago"
        if (gloss := _with_noun(words, word)) and gloss != word["gloss"]:
            word["gloss"], word["senses"] = gloss, [gloss] + [s for s in word["senses"] if s != gloss]
        if word["text"] == "ところ" and words and words[-1]["kind"] == "verb" and (end == len(pieces) or pieces[end].base in ("だ", "です")):
            done = words[-1]["adds"]
            word["gloss"] = "in the middle of" if "ongoing" in done else "just now (did)" if "past" in done else "about to"
            word["senses"] = [word["gloss"], *word["senses"]]
        if word["text"] == "もう" and end + 1 < len(pieces) and pieces[end].text in ("一", "1", "１") and pieces[end + 1].text not in ("時", "月", "日"):
            word["gloss"], word["senses"] = "another; one more", ["another; one more", *word["senses"]]
        if word["text"] == "と" and not quotes and i and pieces[i - 1].pos in INFLECTS:
            must = pieces[i - 1].base == "ない" and (i + 1 == len(pieces) or pieces[i + 1].pos in MARKS)
            word["gloss"] = "have to (with “not”)" if must else "when, if"
            word["senses"] = [word["gloss"]]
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
