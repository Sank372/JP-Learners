"""How numbers and the counters after them are read: 10人 is じゅうにん, 三匹 is さんびき."""
import re

DIGITS = {c: i for i, c in enumerate("〇一二三四五六七八九")} | {c: i % 10 for i, c in enumerate("0123456789０１２３４５６７８９")}
SMALL = {"十": 10, "百": 100, "千": 1000}
BIG = {"万": 10**4, "億": 10**8, "兆": 10**12}
NUMBER = re.compile("[" + "".join([*DIGITS, *SMALL, *BIG]) + "]+(?:[,，][0-9０-９]{3})*(?:[.．][0-9０-９]+[万億兆]?)?")
ONES = ["", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"]
UNITS = {"十": "じゅう", "百": "ひゃく", "千": "せん", "万": "まん", "億": "おく", "兆": "ちょう"}


def value(text: str) -> int | None:
    """二千二十六, 2026, 2,026 or 3万; None if it isn't a whole number."""
    total = part = 0
    digits = ""
    for c in re.sub("[,，]", "", text):
        if c in DIGITS:
            digits += str(DIGITS[c])
        elif c in SMALL:
            part, digits = part + (int(digits) if digits else 1) * SMALL[c], ""
        elif c in BIG:
            total, part, digits = total + ((part + int(digits or 0)) or 1) * BIG[c], 0, ""
        else:
            return None
    return total + part + int(digits or 0)


def _one_by_one(digits: str) -> str:
    return "".join(ONES[DIGITS[c]] or "ゼロ" for c in digits)


def read_number(n: int) -> str:
    if n == 0:
        return "ゼロ"
    if n >= 10**16:
        return _one_by_one(str(n))
    out = ""
    for unit, name in ((10**12, "ちょう"), (10**8, "おく"), (10**4, "まん"), (1, "")):
        part, n = n // unit, n % unit
        if not part:
            continue
        thousands, hundreds, tens, ones = part // 1000, part // 100 % 10, part // 10 % 10, part % 10
        if thousands:
            out += {1: "いっせん" if name else "せん", 3: "さんぜん", 8: "はっせん"}.get(thousands, ONES[thousands] + "せん")
        if hundreds:
            out += {1: "ひゃく", 3: "さんびゃく", 6: "ろっぴゃく", 8: "はっぴゃく"}.get(hundreds, ONES[hundreds] + "ひゃく")
        if tens:
            out += ("" if tens == 1 else ONES[tens]) + "じゅう"
        out += ONES[ones]
        out = (_clip(out) if name == "ちょう" and (ones in (1, 8) or not ones and tens) else out) + name
    return out


def _clip(number: str) -> str:
    """いち, ろく, はち, じゅう and ひゃく before some counters: いっ, ろっ, はっ, じゅっ, ひゃっ."""
    return re.sub("(いち|ろく|はち|じゅう|ひゃく)$", lambda m: m[0][:-1] + "っ", number)


# Each counter: its reading, how the number and it change each other, and its meaning for 1 and for more,
# or one pattern where {} is the number and {th} the number as 1st, 2nd.
# k, s, t, h, f: いっかい, いっさつ, いってん, いっぽん, いっぷん. "3": さん makes it が, ぞ...
# w: ひと and ふた for 1 and 2. x: only 10 changes, じゅっキロ.
COUNTERS = {
    "人": ("にん", "", "person", "people"), "名": ("めい", "", "person (polite)", "people (polite)"),
    "人前": ("にんまえ", "", "serving", "servings"),
    "月": ("がつ", "", "", ""), "時": ("じ", "", "{} o’clock"), "時間": ("じかん", "", "hour", "hours"),
    "分": ("ふん", "f", "minute", "minutes"), "分間": ("ふんかん", "f", "minute", "minutes"), "秒": ("びょう", "", "second", "seconds"),
    "日": ("にち", "", "{th} of the month; {} days"), "日間": ("にちかん", "", "day", "days"), "年": ("ねん", "", "year", "years"),
    "年間": ("ねんかん", "", "year", "years"), "年生": ("ねんせい", "", "{th}-year student"), "週間": ("しゅうかん", "s", "week", "weeks"),
    "年代": ("ねんだい", "", "the {}s"), "周年": ("しゅうねん", "s", "{th} anniversary"), "世紀": ("せいき", "s", "{th} century"),
    "代": ("だい", "", "one’s {}s"), "学期": ("がっき", "", "{th} term"), "晩": ("ばん", "w", "night", "nights"),
    **{c + rest: (kana, "k", one, more) for c in "かヶケカヵ箇ヵ" for rest, kana, one, more in (
        ("月", "かげつ", "month", "months"), ("月間", "かげつかん", "month", "months"), ("所", "かしょ", "place", "places"),
        ("国", "かこく", "country", "countries"), ("国語", "かこくご", "language", "languages"))},
    "本": ("ほん", "h", "(long thing)", "(long things)"), "杯": ("はい", "h", "cup", "cups"),
    "匹": ("ひき", "h", "(small animal)", "(small animals)"), "泊": ("はく", "f", "night", "nights"),
    "回": ("かい", "k", "time", "times"), "階": ("かい", "k3", "{th} floor"), "個": ("こ", "k", "thing", "things"),
    "件": ("けん", "k", "case", "cases"), "軒": ("けん", "k3", "house", "houses"), "戸": ("こ", "k", "house", "houses"),
    "歳": ("さい", "s", "year old", "years old"), "才": ("さい", "s", "year old", "years old"),
    "冊": ("さつ", "s", "book", "books"), "足": ("そく", "s3", "pair", "pairs"), "着": ("ちゃく", "t", "(clothing)", "(clothes)"),
    "頭": ("とう", "t", "(large animal)", "(large animals)"), "点": ("てん", "t", "point", "points"), "通": ("つう", "t", "letter", "letters"),
    "枚": ("まい", "", "(flat thing)", "(flat things)"), "台": ("だい", "", "machine", "machines"),
    "度": ("ど", "", "time; degree", "times; degrees"), "倍": ("ばい", "", "time as much", "times as much"),
    "円": ("えん", "", "yen", "yen"), "円玉": ("えんだま", "", "{}-yen coin"), "円札": ("えんさつ", "", "{}-yen bill"),
    "番": ("ばん", "", "number {}"), "番目": ("ばんめ", "", "{th}"), "番線": ("ばんせん", "", "track {}"), "番地": ("ばんち", "", "house number {}"),
    "号": ("ごう", "", "number {}"), "号室": ("ごうしつ", "", "room {}"), "号車": ("ごうしゃ", "", "car {}"), "丁目": ("ちょうめ", "t", "block {}"),
    "羽": ("わ", "", "bird", "birds"), "位": ("い", "", "{th} place"), "割": ("わり", "", "{0} percent"),
    "課": ("か", "k", "lesson {}"), "章": ("しょう", "s", "chapter {}"), "話": ("わ", "", "episode {}"), "巻": ("かん", "k", "volume {}"),
    "種類": ("しゅるい", "s", "kind", "kinds"), "曲": ("きょく", "k", "song", "songs"), "歩": ("ほ", "f", "step", "steps"),
    "発": ("はつ", "f", "shot", "shots"), "票": ("ひょう", "h", "vote", "votes"), "勝": ("しょう", "s", "win", "wins"), "敗": ("はい", "f", "loss", "losses"),
    "周": ("しゅう", "s", "lap", "laps"), "社": ("しゃ", "s", "company", "companies"), "校": ("こう", "k", "school", "schools"),
    "問": ("もん", "", "question", "questions"), "行": ("ぎょう", "", "line", "lines"), "列": ("れつ", "", "row", "rows"),
    "段": ("だん", "", "step", "steps"), "段階": ("だんかい", "", "stage", "stages"), "字": ("じ", "", "character", "characters"),
    "文字": ("もじ", "w", "character", "characters"), "桁": ("けた", "w", "digit", "digits"), "単語": ("たんご", "", "word", "words"),
    "食": ("しょく", "s", "meal", "meals"), "畳": ("じょう", "", "tatami mat", "tatami mats"), "両": ("りょう", "", "car", "cars"),
    "皿": ("さら", "w", "plate", "plates"), "袋": ("ふくろ", "w", "bag", "bags"), "箱": ("はこ", "w", "box", "boxes"),
    "部屋": ("へや", "w", "room", "rooms"), "切れ": ("きれ", "w", "slice", "slices"), "組": ("くみ", "w", "pair; group", "pairs; groups"),
    "通り": ("とおり", "w", "way", "ways"), "口": ("くち", "w", "bite", "bites"), "粒": ("つぶ", "w", "grain", "grains"),
    **{mark: ("ぱーせんと", "x", "percent", "percent") for mark in ("%", "％", "パーセント")},
    "キロ": ("きろ", "x", "kilo (kg or km)", "kilos (kg or km)"), "センチ": ("せんち", "x", "centimeter", "centimeters"),
    "ページ": ("ぺーじ", "x", "page", "pages"), "メートル": ("めーとる", "", "meter", "meters"), "グラム": ("ぐらむ", "", "gram", "grams"),
    "リットル": ("りっとる", "", "liter", "liters"), "ドル": ("どる", "", "dollar", "dollars"), "ユーロ": ("ゆーろ", "", "euro", "euros"),
}
VOICED = dict(zip("かきくけこさしすせそはひふへほ", "がぎぐげござじずぜぞばびぶべぼ"))
HALF = dict(zip("はひふへほ", "ぱぴぷぺぽ"))
DAYS = {1: "いちにち", 2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか", 6: "むいか", 7: "なのか", 8: "ようか",
        9: "ここのか", 10: "とおか", 14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか"}
THINGS = "ひとつ ふたつ みっつ よっつ いつつ むっつ ななつ やっつ ここのつ".split()
MONTHS = "January February March April May June July August September October November December".split()
# Counters that take し or よ, しち and く where the others take よん, なな and きゅう.
SHORT = {"月": ("し", "しち", "く"), "時": ("よ", "しち", "く"), "時間": ("よ", "しち", "く"), "日": ("よん", "しち", "く"),
         "日間": ("よん", "しち", "く"), "人": ("よ", "しち", "きゅう"), "人前": ("よ", "しち", "きゅう"), "年": ("よ", "なな", "きゅう"),
         "年間": ("よ", "なな", "きゅう"), "年生": ("よ", "なな", "きゅう")}


def read_count(n: int, counter: str) -> str:
    """The number `n` together with its counter."""
    kana, change, *_ = COUNTERS[counter]
    if counter in ("日", "日間") and n in DAYS:
        return DAYS[n] + ("かん" if counter == "日間" else "")
    if counter == "人" and n in (1, 2):
        return ("ひとり", "ふたり")[n - 1]
    if change == "w" and n in (1, 2):
        return ("ひと", "ふた")[n - 1] + kana
    if counter in ("歳", "才") and n == 20:
        return "はたち"
    if counter == "番" and n == 110:
        return "ひゃくとおばん"  # the police
    if n == 0 and counter in ("時", "度", "点"):
        return "れい" + kana
    number, last = read_number(n), n % 10
    if counter in SHORT and last in (4, 7, 9):
        number = number[:-len(ONES[last])] + SHORT[counter][(4, 7, 9).index(last)]
    tens = last == 0 and n % 100 != 0
    if change == "x":
        return (_clip(number) if tens else number) + kana
    if change in ("", "w"):
        return number + kana
    clips = last in (1, 8) or tens or change[0] in "khf" and (last == 6 or n % 1000 and n % 100 == 0)
    if clips:
        return _clip(number) + (HALF[kana[0]] + kana[1:] if change[0] in "hf" else kana)
    if last == 3 or n and n % 1000 == 0:  # after ん
        if change[0] == "h" or change.endswith("3") and last == 3:
            return number + VOICED[kana[0]] + kana[1:]
        if change[0] == "f":
            return number + HALF[kana[0]] + kana[1:]
    if change[0] == "f" and last == 4 and kana[0] == "ふ":
        return number + HALF[kana[0]] + kana[1:]
    return number + kana


def _some(number: str, counter: str) -> str:
    """何人, 何十本 and 数百円: 何 or 数, perhaps with 十, 百, 千 or 万, before a counter."""
    kana, change, *_ = COUNTERS.get(counter, ("", "", "", ""))
    start, units = ("なん" if number[0] == "何" else "すう"), number[1:]
    if not units:
        if start == "すう" and counter in ("日", "日間"):
            return "すうじつ" + kana[2:]
        after = {"h": VOICED, "f": HALF}.get(change[:1]) or (VOICED if change.endswith("3") else {})
        return start + (after.get(kana[:1], kana[:1]) if start == "なん" else kana[:1]) + kana[1:]
    size = 1
    for c in units:
        size *= SMALL.get(c) or BIG[c]
    spoken = "".join(UNITS[c] for c in units)
    whole = read_count(size, counter) if counter and size < 10**8 and change != "w" else spoken + kana
    if len(units) == 1 and units == "万":
        whole = whole.removeprefix("いち")
    elif len(units) > 1:
        whole = spoken + kana
    if start == "なん":
        whole = {"ひ": "び", "せ": "ぜ"}.get(whole[0], whole[0]) + whole[1:]
    return start + whole


def count_text(number: str, counter: str, share: bool = False) -> str:
    """How a number as it is written, or 何, is read with its counter."""
    if number[0] in "何数":
        return _some(number, counter)
    kana = COUNTERS[counter][0] if counter else ""
    n = value(number)
    if n is None:  # 3.5 is さんてんご
        whole, _, rest = re.sub("[,，]", "", number).replace("．", ".").partition(".")
        big = UNITS[rest[-1]] if rest[-1] in BIG else ""
        start = _clip(read_number(value(whole)) if value(whole) else "れい").replace("ろっ", "ろく").replace("ひゃっ", "ひゃく")
        return start + "てん" + _one_by_one(rest.rstrip("万億兆")) + big + kana
    if not counter and number[0] in "0０" and len(number) > 1:  # a phone number
        return _one_by_one(number)
    if share:
        return read_number(n) + "ぶん"
    return read_count(n, counter) if counter else read_number(n)


def read_about(low: int, counter: str) -> str:
    """二、三人: `low` or the next number, which both keep their plain reading: にさんにん."""
    first = {4: "し", 7: "しち", 9: "く"}.get(low, ONES[low])
    if counter == "日":
        return first + {2: "ふつか", 4: "よっか", 8: "はちにち"}.get(low + 1, ONES[low + 1] + "にち")
    return first + (read_count(low + 1, counter) if counter else ONES[low + 1])


def nth(n: int) -> str:
    return f"{n}" + ("th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def meaning(number: str, counter: str) -> str:
    """What a number means with its counter: 10人 is "10 people"."""
    if number[0] in "何数":
        return _some_meaning(number, counter)
    if not counter:
        return number
    n = value(number)
    one, *more = COUNTERS[counter][2:]
    if n is None:
        if number[-1] in BIG:  # 1.5万円 is 15,000 yen
            number = f"{round(float(re.sub('[,，]', '', number[:-1]).replace('．', '.')) * BIG[number[-1]]):,}"
        return f"{number} {more[0] if more else counter}"
    if counter == "月":
        return MONTHS[n - 1] if 1 <= n <= 12 else ""
    if counter == "割":
        return f"{n * 10} percent"
    if counter == "日" and n == 1:
        return "1 day"
    if counter == "年" and n > 1000:
        return f"the year {n}"
    if counter == "代" and n == 10:
        return "one’s teens"
    if not more:
        return one.replace("{th}", nth(n)).replace("{}", f"{n:,}")
    return f"{n:,} {one if n == 1 else more[0]}"


ASKS = {"時": "what time", "月": "what month", "日": "what day; how many days", "番": "what number", "階": "which floor", "代": "what age group",
        "年": "what year; how many years", "年生": "what year of school", "番目": "which (in order)", "円": "how much (yen)",
        "歳": "how old", "才": "how old", "度": "how many times", "番線": "which track", "号室": "which room", "号車": "which car", "丁目": "which block",
        "位": "what place", "課": "which lesson", "章": "which chapter", "話": "which episode", "巻": "which volume", "世紀": "which century",
        "周年": "which anniversary", "割": "what percentage", "号": "what number", "番地": "what house number", "年代": "which decade", "学期": "which term"}
SEVERAL = {"十": "dozens of", "百": "hundreds of", "千": "thousands of", "万": "tens of thousands of", "十万": "hundreds of thousands of",
           "百万": "millions of", "千万": "tens of millions of", "億": "hundreds of millions of"}


def _some_meaning(number: str, counter: str) -> str:
    things = (COUNTERS[counter][3:] or [""])[0] if counter else ""
    if number == "何":
        return ASKS.get(counter) or (f"how many {things}" if things else "")
    if number == "数":
        return f"several {things}" if things else ""
    amount = SEVERAL.get(number[1:], "")
    return f"{amount} {things}" if amount and things else amount.removesuffix(" of")
