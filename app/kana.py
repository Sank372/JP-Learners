"""Kana to Hepburn romaji."""
import re

_ROWS = {"": "あいうえお", "k": "かきくけこ", "s": "さしすせそ", "t": "たちつてと", "n": "なにぬねの",
         "h": "はひふへほ", "m": "まみむめも", "r": "らりるれろ", "g": "がぎぐげご", "z": "ざじずぜぞ",
         "d": "だぢづでど", "b": "ばびぶべぼ", "p": "ぱぴぷぺぽ"}
ROMAJI = {kana: c + v for c, row in _ROWS.items() for kana, v in zip(row, "aiueo")}
ROMAJI |= {"し": "shi", "ち": "chi", "つ": "tsu", "ふ": "fu", "じ": "ji", "ぢ": "ji", "づ": "zu",
           "や": "ya", "ゆ": "yu", "よ": "yo", "わ": "wa", "を": "o", "ん": "n", "ゔ": "vu",
           "ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o", "ゃ": "ya", "ゅ": "yu", "ょ": "yo"}
for _k in "きぎにひびぴみり":
    ROMAJI |= {_k + s: ROMAJI[_k][0] + "y" + v for s, v in zip("ゃゅょ", "auo")}
for _k in "しちじ":
    ROMAJI |= {_k + s: ROMAJI[_k][:-1] + v for s, v in zip("ゃゅょぇ", "auoe")}
ROMAJI |= {"ふぁ": "fa", "ふぃ": "fi", "ふぇ": "fe", "ふぉ": "fo", "てぃ": "ti", "でぃ": "di",
           "うぃ": "wi", "うぇ": "we", "うぉ": "wo", "ゔぁ": "va", "ゔぃ": "vi", "ゔぇ": "ve", "ゔぉ": "vo",
           "とぅ": "tu", "どぅ": "du", "でゅ": "dyu", "つぁ": "tsa"}


def hiragana(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヴ" else c for c in text)


def romaji(kana: str, keep_final_u: bool = False) -> str:
    """`keep_final_u` is for verbs like おもう, which is omou and not omō."""
    kana = hiragana(kana)
    if keep_final_u and kana.endswith("う"):
        return romaji(kana[:-1]) + "u"
    out, i, double = "", 0, False
    while i < len(kana):
        size = 2 if kana[i:i + 2] in ROMAJI else 1
        piece = kana[i:i + size]
        i += size
        if piece == "っ":
            double = True
            continue
        if piece == "ー":
            out = out[:-1] + _LONG.get(out[-1:], out[-1:])
            continue
        sound = ROMAJI.get(piece, piece)
        if double and sound[0] not in "aiueo":
            sound = ("t" if sound.startswith("ch") else sound[0]) + sound
        double = False
        if out.endswith("n") and kana[i - size - 1:i - size] == "ん" and sound[0] in "aiueoy":
            sound = "'" + sound
        out += sound
    return re.sub("ou|oo", "ō", out).replace("uu", "ū").replace("aa", "ā").replace("ee", "ē")


_LONG = dict(zip("aiueo", "āīūēō"))
