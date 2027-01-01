"""How each piece of a sentence is read, worked out on this computer.

Sudachi cuts the text and gives every piece one reading, now and then a rare or a wrong one. Here
JMdict's own readings, the words around a piece and a list of everyday readings put that right.
"""
import re
import threading
from collections import namedtuple

from sudachipy import Dictionary, SplitMode

from app.counting import COUNTERS, NUMBER, count_text
from app.dictionary import KANJI, cut, entries, heads, kana_of
from app.kana import hiragana

Piece = namedtuple("Piece", "text pos sub kind form base norm reading")
_tokenizer = Dictionary(dict="small").tokenizer(SplitMode.C)
_lock = threading.Lock()  # one tokenizer, shared by the server's threads

MARKS = ("補助記号", "空白", "記号")
SOME = re.compile("[何数][十百千万億兆]*")  # 何, 何十, 数百

# Everyday readings, for words Sudachi reads in a formal, old or wrong way.
READINGS = dict(pair.split(":") for pair in """
明日:あした 明後日:あさって 一昨日:おととい 一昨年:おととし 半日:はんにち 閏年:うるうどし 幾日:いくにち 上半期:かみはんき 下半期:しもはんき
私:わたし 私達:わたしたち 私たち:わたしたち 兄さん:にいさん 姉さん:ねえさん 家人:かじん 初対面:しょたいめん 彼奴:あいつ 尼:あま 翁:おきな 皇女:こうじょ
何か:なにか 何も:なにも 何ら:なんら 彼処:あそこ この間:このあいだ その間:そのあいだ その後:そのご 早々:そうそう 一途:いちず 一端:いったん 一目:ひとめ
家中:いえじゅう お家:おうち 横道:よこみち 山道:やまみち 河口:かこう 谷底:たにぞこ 西風:にしかぜ 河川敷:かせんじき 通行止め:つうこうどめ 下界:げかい 上方:じょうほう
富士山:ふじさん 停留所:ていりゅうじょ 給油所:きゅうゆじょ 研究所:けんきゅうじょ 保健所:ほけんじょ 派出所:はしゅつじょ 脱衣所:だついじょ 療養所:りょうようじょ
診療所:しんりょうじょ 相談所:そうだんじょ 製鉄所:せいてつじょ 保養所:ほようじょ 預かり所:あずかりじょ 紹介所:しょうかいじょ 案内所:あんないじょ
鶏肉:とりにく 昼飯:ひるめし 塩水:しおみず 乾物:かんぶつ 茸:きのこ 木の実:きのみ 蛙:かえる 蜻蛉:とんぼ 水鳥:みずとり
片:かた 気:き 正気:しょうき 洒落:しゃれ
背:せ 左腕:ひだりうで 右腕:みぎうで 乳房:ちぶさ 白髪:しらが 鼻血:はなぢ 悪阻:つわり 疫病:えきびょう 気に入り:きにいり
科:か 階:かい 局:きょく 隙:すき 幸:さち 札:ふだ お札:おさつ 雑:ざつ 塵:ちり 銭:ぜに 族:ぞく 仏:ほとけ 民:たみ 類:るい 管:かん 弘法:こうぼう 一か八か:いちかばちか 幸か不幸か:こうかふこうか
悪:あく 公:おおやけ 行:ぎょう 室:しつ 尺:しゃく 長:ちょう 版:はん 歩:ほ 房:ふさ 露:つゆ 薪:まき 宛:あて 観:かん 宴:うたげ 艶:つや
上品:じょうひん 下品:げひん 格好いい:かっこいい どうでも良い:どうでもいい 奇怪:きかい 高名:こうめい 軽々:かるがる 位置付け:いちづけ 仮令:たとえ 転生:てんせい
宝物:たからもの 絹糸:きぬいと 帆船:はんせん 小刀:こがたな 土器:どき 珠算:しゅざん 古文書:こもんじょ 扇形:おうぎがた 別棟:べつむね 歩兵:ほへい 旗色:はたいろ 漁場:ぎょじょう
穀倉:こくそう 同人:どうじん 賓客:ひんきゃく 胡坐:あぐら 敷き布団:しきぶとん 日焼け止め:ひやけどめ 完全試合:かんぜんじあい ちり紙:ちりがみ 下さる:くださる
弾ける:ひける 蒸す:むす 温い:ぬるい 擦る:こする 集る:あつまる 埋もれる:うもれる 見出す:みいだす 帰す:かえす 煩い:うるさい 準える:なぞらえる 弛む:たるむ
""".split())
# Written like a word in the dictionary, but nearly always something else in a sentence.
NOT_WORDS = {"木の下", "木の間", "彼の", "所か", "今日は", "為に", "行けない", "行けません"}
NOT_NUMBERS = {"一番", "十分", "万年", "万歳", "万人"}
RARER = {"潜る"}  # JMdict marks only the less usual reading of these as common

FOOD = {"料理", "カレー", "味", "食べ物", "飲む", "飲み物", "ラーメン", "キムチ", "唐辛子", "スープ", "ソース", "鍋", "わさび", "韓国", "タイ", "麻婆豆腐",
        "口", "これ", "それ", "あれ", "食べる", "おいしい", "美味しい", "甘い", "酒", "お酒", "つゆ", "汁", "味噌", "漬物", "菓子", "お菓子", "スナック", "麺", "味付け"}
ROOMY = {"腹", "お腹", "おなか", "小腹", "電車", "バス", "地下鉄", "道", "道路", "車内", "店", "店内", "レストラン", "カフェ", "食堂", "高速", "街"}
GOODS = {"魚", "野菜", "果物", "花", "朝", "買う", "行く", "食べる", "新鮮", "買い物"}
FEELINGS = {"夢", "希望", "疑問", "不安", "不満", "感情", "気持ち", "イメージ", "印象", "興味", "疑い", "野望", "恨み"}
OPENERS = {"花", "つぼみ", "桜", "心", "差", "距離", "傘", "展覧会"}
PICTURES = {"絵", "漫画", "マンガ", "イラスト", "図", "線", "似顔絵", "地図", "お絵描き", "円", "輪"}
HABITS = {"タバコ", "たばこ", "煙草", "酒", "お酒", "仕事", "会社", "学校", "大学", "バイト", "アルバイト", "部活", "冗談", "旅行", "習慣", "ゲーム", "勉強", "留学",
          "結婚", "いたずら", "悪口", "無駄遣い", "の", "こと", "ダイエット", "練習"}
METALS = {"銀", "銅", "プラチナ", "鉱山", "採掘", "純度"}
HORNED = {"鹿", "牛", "鬼", "羊", "ヤギ", "山羊", "サイ", "トナカイ", "カブトムシ", "動物", "生える"}

Near = namedtuple("Near", "text seen topic mark last next before after")


# Words with more than one everyday reading: how their kanji is read here, decided by what is around them.
# `topic` is the noun the word is about, or else all the words in its sentence.
CHOICES = {
    "開く": lambda n: "ひら" if n.mark == "を" or n.after[:1] == "れ" or n.topic & OPENERS or not n.before + n.after else "あ",
    "空く": lambda n: "す" if n.topic & ROOMY else "あ",
    "辛い": lambda n: "から" if n.topic & FOOD or re.search("辛い(もの|物)", n.before) or re.match("もの(?!がある|だ|です)|物|の(が|は|も)?(苦手|好き|平気|大丈夫|食べ)", n.after) else "つら",
    "抱く": lambda n: "いだ" if n.topic & FEELINGS else "だ",
    "描く": lambda n: "か" if n.topic & PICTURES else "えが",
    "止める": lambda n: "や" if n.topic & HABITS or not n.mark and re.match("て|ろ|な|よ", n.after) else "と",
    "得る": lambda n: "う" if n.text == "得る" and n.last and n.last.pos == "動詞" and n.last.form.startswith("連用形") else "え",
    "被る": lambda n: "こうむ" if n.topic & {"被害", "損害", "恩恵", "迷惑", "影響", "不利益", "損失"} else "かぶ",
    "潜る": lambda n: "くぐ" if n.topic & {"門", "鳥居", "のれん", "暖簾", "トンネル", "網"} else "もぐ",
    "弾く": lambda n: "はじ" if n.topic & {"指", "水", "玉", "球", "そろばん", "油"} else "ひ",
    "拘る": lambda n: "かかわ" if n.before.endswith("に") and n.after[:1] in "ずわ" else "こだわ",
    "市場": lambda n: "いちば" if n.seen & GOODS else "しじょう",
    "金": lambda n: "きん" if n.seen & METALS or re.match("(の(指輪|メダル|延べ棒|ネックレス|時計|価格|色|卵|斧|装飾|糸|像|冠|器|杯|塊|粒|ピアス)|[0-9０-９一二三]+グラム|色)", n.after) else "かね",
    "米": lambda n: "べい" if n.next and n.next.pos in ("名詞", "接尾辞") and not re.match("作|農家|粉|屋|不足|騒動|価格|俵|びつ|ぬか|袋|粒|倉", n.after)
        or re.search("[日欧対反親在渡]$", n.before) else "こめ",
    "数": lambda n: "すう" if n.next and n.next.pos in ("名詞", "接尾辞") else "かず",
    "実": lambda n: "じつ" if re.match("[はに]|の(?!なる|ある|つ)|を言", n.after) and not re.search("[のなこそ]$", n.before) else "み",
    "種": lambda n: "しゅ" if re.search("(この|その|あの|ある|どの|各|同)$", n.before) or re.match("の(保存|起源|多様)|が絶滅", n.after) else "たね",
    "空": lambda n: "から" if re.match("の?(びん|ビン|瓶|箱|缶|コップ|グラス|皿|財布|容器|ボトル|ペットボトル|器|袋|カップ|バケツ|ケース|鞄|かばん|バッグ|部屋|弁当)|に(な|し|す)|っぽ", n.after)
        or n.last and n.last.text in ("は", "が", "も") and re.match("だ|です|でし|じゃ|では", n.after) else "そら",
    "品": lambda n: "ひん" if re.match("[がのはも]?(ある|あり|あっ|な[いくかさ]|い[いけ]|よ[いくか]|良|悪|わる)", n.after) else "しな",
    "表": lambda n: "おもて" if n.seen & {"裏", "玄関"} or re.match("[にで](出|遊|待|立)|が(騒|賑)|通り", n.after)
        or re.search("(紙|封筒|コイン|硬貨|カード|はがき|葉書|家|店)の$", n.before) else "ひょう",
    "寒気": lambda n: "かんき" if re.match(".?(流れ|入|南下|緩|強|居座)|の影響|団", n.after) else "さむけ",
    "夜": lambda n: "よ" if re.match("[がも](明|更|ふけ|あけ)|を(明|徹)|な(べ|が)|もす", n.after) else "よる",
    "年": lambda n: "ねん" if re.match("に?[一二三四五六数何0-9０-９]", n.after) else "とし",
    "後": lambda n: "のち" if re.match("に(?!残|続|引|も|は|な|回|し|下が|付|つ|す|戻|並|来|い)|の(世|時代)", n.after) and not re.search("[のたこそ]$", n.before) else "あと",
    "今日": lambda n: "こんにち" if re.match("では|の(社会|世界|日本|技術|状況|経済|問題)|に(至|おい)", n.after) else "きょう",
    "分": lambda n: "ぶ" if re.match("が(悪|ある|薄)", n.after) else "ぶん",
    "間": lambda n: "ま" if re.search("(知らぬ|知らない|あっという|束の|つかの|寝る|見る)$", n.before) or re.match("に(合|あ[いうわっ])|が(悪|抜|良|い[いく]|よ|持[たてち]|空)|を(置|お[いく]|取|空|あけ)|もな[くい]|違", n.after) else "あいだ",
    "側": lambda n: "そば" if re.match("に(い[るてたなま]|居|お[いか]|置|寄|座|つ|付|来)", n.after) and re.search("の$", n.before)
        and not re.search("[ちらうこ左右内外]の$", n.before) else "がわ",
    "額": lambda n: "ひたい" if n.seen & {"汗", "手", "傷", "しわ", "皺", "髪", "前髪", "熱", "キス", "拭く", "拭う", "当てる", "猫", "ぶつける"} else "がく",
    "節": lambda n: "せつ" if re.search("(その|この|第.|次の)$", n.before) else "ふし",
    "都": lambda n: "みやこ" if re.search("[のな]$", n.before) else "と",
    "角": lambda n: "つの" if n.seen & HORNED else "かど",
    "床": lambda n: "とこ" if re.match("に(就|つ[いくか])|を(敷|取|上げ|あげ)|屋", n.after) else "ゆか",
    "値": lambda n: "ね" if re.match("が(上|下|張|あが|さが|高|つ|付)|を(上げ|下げ|付|つ)|段", n.after) else "あたい",
    "縁": lambda n: "ふち" if re.search("(眼鏡|メガネ|めがね|茶碗|皿|カップ|コップ|窓|池|プール|グラス|目|帽子)の$", n.before) else "えん",
    "下": lambda n: "もと" if re.search("(先生|監督|指導|条件|支配|協力|教授|師匠|法|名|指揮|管理|監視|合意|了解|前提|太陽|親|両親|祖父母)の$", n.before) else "した",
    "人気": lambda n: "ひとけ" if re.match("[のが]な[いく](道|通|場所|所|ところ|公園|路地|森|山|海|校舎|廊下|駅)", n.after) else "にんき",
    "大分": lambda n: "おおいた" if re.match("県|市|駅|空港|[にでへ](行|住|着|旅|帰|引|来|は|も|生)|から|の|出身|$", n.after) else "だいぶ",
    "一途": lambda n: "いっと" if re.search("の$", n.before) and n.after[:1] == "を" else "いちず",
    "早々": lambda n: "はやばや" if n.after[:1] == "と" else "そうそう",
    "主": lambda n: "あるじ" if re.search("(家|館|宿|店|城|屋敷)の$", n.before) else "おも" if re.match("[なに]", n.after) else "しゅ" if n.after.startswith("として") else "ぬし",
    "方": lambda n: "かた" if re.search("(この|あの|その|こちらの|どの|[おご御].{1,4}の|(外国|初めて|女性|男性|担当|他|ほか|関係|高齢|年配|年上|目上|一人暮らし|希望|専門)の)$", n.before)
        and not re.match("[がは]?(い[いか]|よ[いか]|良|好き|得|早|速|安|高|大き|小さ|多|少)", n.after)
        or n.last and n.last.pos in ("動詞", "助動詞") and re.match("は[^う]|も|へ|に|[、,]|いらっ|々|で", n.after) else "ほう",
}
DAYS = dict(zip("月火水木金土日", "げつ か すい もく きん ど にち".split()))  # 月・水・金
ENDS = {kana: row[2] for row in ("わいうえお", "かきくけこ", "がぎぐげご", "さしすせそ", "まみむめも") for kana in row}


def _best(base: str) -> str:
    found = heads(base)
    return max(found, key=found.get)


def _everyday(base: str) -> bool:
    return any(heads(base).values())


def _verb(text: str, base: str, form: str) -> Piece:
    return Piece(text, "動詞", "一般", "五段", form, base, base, _best(base) + hiragana(text[len(cut(base)[0]):]))


def _adjective(text: str, base: str, form: str) -> Piece:
    return Piece(text, "形容詞", "一般", "形容詞", form, base, base, _best(base) + hiragana(text[len(cut(base)[0]):]))


# Adjectives of their own, which Sudachi takes for a verb and "not".
ONE_ADJECTIVE = set("つまらない 詰まらない 詰らない つまんない くだらない 下らない たまらない 堪らない すまない 済まない かなわない 敵わない 計り知れない 思いがけない".split())
WILL = Piece("う", "助動詞", "*", "助動詞-ウ", "終止形-一般", "う", "う", "う")
SEEMS = Piece("そう", "形状詞", "助動詞語幹", "*", "*", "そう", "そう", "そう")


def _mended(out: list[Piece], i: int) -> tuple[int, list[Piece]] | None:
    """Words Sudachi cuts in the wrong place, such as 話|さ|せる: how many pieces to replace, and with what."""
    p, q, r = (out[i:i + 3] + [None, None])[:3]
    if q and p.pos == "動詞" and q.pos == "助動詞" and q.base == "ない" and p.text + "ない" in ONE_ADJECTIVE:
        return 2, [Piece(p.text + q.text, "形容詞", "一般", "形容詞", q.form, p.text + "ない", p.text + "ない", p.reading + q.reading)]
    if q and p.base == "知る" and q.base == "せる":  # 知らせる is "to let know", a verb of its own
        return 2, [Piece(p.text + q.text, "動詞", "一般", "下一段-サ行", q.form, "知らせる", "知らせる", p.reading + q.reading)]
    if not KANJI.search(p.text):
        return None
    if p.base.endswith("ずる") and "じ" in p.text and heads(p.base[:-2] + "じる"):  # 信じる, not the older 信ずる
        return 1, [p._replace(base=p.base[:-2] + "じる", norm=p.base[:-2] + "じる")]
    if p.pos == "名詞" and p.text.endswith("そう") and _everyday(p.text[:-2] + "い"):  # 軽そう
        return 1, [_adjective(p.text[:-2], p.text[:-2] + "い", "語幹-一般"), SEEMS]
    if p.pos == "名詞" and p.text[-1] == "い" and _everyday(p.text) and not any(s["pos"][0] == "n" for e in entries(p.text) for s in e["senses"]):
        return 1, [_adjective(p.text, p.text, "終止形-一般")]  # 強い, taken for a noun
    if p.form.startswith("仮定形") and p.base.endswith("ける") and max(heads(p.base[:-2] + "い").values(), default=0) > max(heads(p.base).values(), default=0):  # 白ければ
        return 1, [_adjective(p.text, p.base[:-2] + "い", p.form)]
    if not q:
        return None
    if q.sub == "助動詞語幹" and q.text == "そう" and p.pos == "動詞" and _everyday(p.text + "す"):  # 試そう, and 走り出そう
        usual = max((e["common"] for e in entries(p.base)), default=0)
        if p.text == "出" and i and out[i - 1].text == "を" or p.text != "出" and max(heads(p.text + "す").values()) > usual:
            return 2, [_verb(p.text + "そ", p.text + "す", "意志推量形-一般"), WILL]
    if p.form == "連用形-イ音便" and p.base.endswith("く") and q.text[0] in "だで" and heads(p.base[:-1] + "ぐ"):  # 研いだ
        return 1, [_verb(p.text, p.base[:-1] + "ぐ", p.form)]
    if p.pos not in ("名詞", "代名詞", "接頭辞") or not KANJI.fullmatch(p.text[-1]):
        return None
    if q.base == "する" and q.text in ("さ", "し", "せ") and _everyday(p.text + "す") \
            and (q.text == "さ" and r and r.base in ("せる", "れる") or not any(c.startswith("vs") for e in entries(p.text) for s in e["senses"] for c in s["pos"])):
        return 2, [_verb(p.text + q.text, p.text + "す", "連用形-一般" if q.text == "し" else "未然形-一般")]  # 話させる, 手渡したい
    if q.text == "さ" and r and r.base == "せる" and _everyday(p.text + "る") and not heads(p.text + "す"):  # 着させる
        return 1, [_verb(p.text, p.text + "る", "未然形-一般")]
    if q.text == "みたい" and i and out[i - 1].text == "を" and _everyday(p.text + "む"):  # 服を畳みたい
        return 2, [_verb(p.text + "み", p.text + "む", "連用形-一般"), Piece("たい", "助動詞", "*", "助動詞-タイ", "終止形-一般", "たい", "たい", "たい")]
    if q.text == "が" and r and r.base == "ない" and _everyday(p.text + "ぐ") \
            and (p.text == "注" or not any(e["common"] for e in entries(p.text) if p.text in e["kanji"])):  # 担がない
        return 3, [_verb(p.text + "が", p.text + "ぐ", "未然形-一般"), r._replace(pos="助動詞", sub="*")]
    if q.text == "もう" and _everyday(p.text + "む") and (not r or r.pos in (*MARKS, "助詞")):  # 畳もう
        return 2, [_verb(p.text + "も", p.text + "む", "意志推量形-一般"), WILL]
    return None


def _split_numbers(out: list[Piece]) -> list[Piece]:
    """何時, 一度 and 一時 come as one piece, with a rarer reading: cut them into number and counter."""
    new = []
    for i, p in enumerate(out):
        if (nth := re.fullmatch(f"第({NUMBER.pattern})", p.text)) and i + 1 < len(out) and out[i + 1].text in COUNTERS:  # 第一話
            new.append(Piece("第", "接頭辞", "*", "*", "*", "第", "第", "だい"))
            new.append(Piece(nth[1], "名詞", "数詞", "*", "*", nth[1], nth[1], count_text(nth[1], "")))
            continue
        count = re.fullmatch(f"({SOME.pattern}|{NUMBER.pattern})({'|'.join(COUNTERS)})", p.text)
        if p.text == "一杯" and not (i and out[i - 1].text in ("を", "もう", "あと", "と") or i + 1 < len(out) and out[i + 1].base in ("飲む", "いかが")):
            count = None  # "full, a lot", not a glass of something
        elif p.text == "一杯":
            pass
        elif p.text == "十分":  # ten minutes beside these, otherwise "enough"
            after = out[i + 1] if i + 1 < len(out) else None
            if not (i and out[i - 1].sub == "数詞" or after and {after.text, after.base} & MINUTES):
                count = None
        elif count and (p.pos not in ("名詞", "代名詞") or p.sub == "固有名詞" or p.text[0] == "数" or (p.text in NOT_NUMBERS or count[1] in ("万", "億", "兆"))
                        and not (i and (out[i - 1].sub == "数詞" or SOME.fullmatch(out[i - 1].text)))):  # but 何|万人
            count = None
        if count:
            new.append(Piece(count[1], "名詞", "数詞", "*", "*", count[1], count[1], count_text(count[1], "")))
            new.append(Piece(count[2], "名詞", "普通名詞", "*", "*", count[2], count[2], COUNTERS[count[2]][0]))
        else:
            new.append(p)
    for i, p in enumerate(new):  # いち and ほん are いっぽん together, inside a phrase too
        if i and p.text in COUNTERS and new[i - 1].sub == "数詞":
            j = i - 1
            while j and new[j - 1].sub == "数詞":
                j -= 1
            number = "".join(q.text for q in new[j:i])
            if NUMBER.fullmatch(number) or SOME.fullmatch(number):
                whole, size = count_text(number, p.text), len(COUNTERS[p.text][0])
                new[j:i + 1] = [new[j]._replace(reading=whole[:-size]), *(q._replace(reading="") for q in new[j + 1:i]), p._replace(reading=whole[-size:])]
    return new


MINUTES = {"ほど", "くらい", "ぐらい", "間", "後", "前", "以内", "だけ", "しか", "おき", "ごと", "かかる", "待つ", "歩く", "遅れる"}


def _share(run: list[Piece], end: str, kana: str) -> list[Piece] | None:
    """Share the reading of a whole phrase out over its pieces: よがあける over 夜, が and 明ける. `end` is
    the last piece as the dictionary writes it."""
    pattern = ""
    for p, text in zip(run, [p.text for p in run[:-1]] + [end]):
        kanji, tail = cut(text)
        if kanji:
            pattern += f"({re.escape(p.reading.removesuffix(hiragana(cut(p.text)[1])))}|.+?)"
        pattern += re.escape(hiragana(tail))
    fits = re.fullmatch(pattern, kana)
    if not fits:
        return None
    found = iter(fits.groups())
    return [p._replace(reading=next(found) + hiragana(cut(p.text)[1])) if cut(p.text)[0] else p for p in run]


def _listed(run: list[Piece]) -> list[Piece] | None:
    """The pieces of a phrase the dictionary has, read as it says, or None if it has no such phrase."""
    first, last = run[0], run[-1]
    lead = "".join(p.text for p in run[:-1])
    if any(p.pos in MARKS or p.sub == "数詞" for p in run) or not KANJI.search(lead + last.text):
        return None
    for end in dict.fromkeys((last.text, last.base)):
        form = lead + end
        if form in READINGS:
            kana = [READINGS[form]]
        elif form in NOT_WORDS or len(run) == 1 or last.pos in ("助詞", "助動詞") or first.pos in ("助詞", "助動詞") or last.base == "来る":
            continue
        else:
            kana = [k for e in sorted(entries(form), key=lambda e: -e["common"]) if form in e["kanji"] for k in kana_of(e)]
        if not kana:
            continue
        now = "".join(p.reading for p in run[:-1]) + (last.reading if end == last.text else
                                                      last.reading.removesuffix(hiragana(cut(last.text)[1])) + hiragana(cut(end)[1]))
        if now in kana:
            return run
        for k in kana:
            if fitted := _share(run, end, k):
                return fitted
    return None


def _near(out: list[Piece], i: int) -> Near:
    start = end = i
    while start and out[start - 1].text not in "。！？!?\n":
        start -= 1
    while end + 1 < len(out) and out[end + 1].text not in "。！？!?\n":
        end += 1
    seen = {w for q in out[start:end + 1] for w in (q.text, q.base)}
    mark, topic = "", set()
    for j in range(i - 1, start - 1, -1):
        if out[j].pos == "助詞" and out[j].text in ("を", "が", "は", "も", "に", "の", "って") and j > start:
            mark = out[j].text
            topic = {out[j - 1].text, out[j - 1].base}
            break
        if out[j].pos in ("動詞", "形容詞"):
            break
    follows = out[i + 1] if i < end else None
    if follows and follows.pos == "名詞":  # 辛いカレー
        topic |= {follows.text}
    return Near(out[i].text, seen, topic or seen, mark, out[i - 1] if i > start else None, follows,
                "".join(q.text for q in out[start:i]), "".join(q.text for q in out[i + 1:end + 1]))


def _alone(out: list[Piece], i: int) -> bool:
    """Is this noun a word of its own, and not a part of a longer one such as 公務員?"""
    return not (i and out[i - 1].pos in ("名詞", "接頭辞") or i + 1 < len(out) and out[i + 1].pos in ("名詞", "接尾辞"))


def _checked(out: list[Piece], i: int) -> Piece:
    """One piece with the reading that its neighbours, the list above or the dictionary give it."""
    p = out[i]
    kanji, tail = cut(p.text)
    if not kanji or p.sub in ("数詞", "固有名詞") and p.text != "大分" or p.base == "来る":
        return p
    if p.pos in ("動詞", "形容詞"):
        known = heads(p.base)
        if kanji != cut(p.base)[0] or not known or not p.reading.endswith(hiragana(tail)):
            return p
        now = p.reading[:len(p.reading) - len(tail)]
        if p.base in CHOICES:
            now = CHOICES[p.base](_near(out, i))
        elif p.base in READINGS:
            now = READINGS[p.base].removesuffix(cut(p.base)[1])
        elif now not in known or not known[now] and any(known.values()) and p.base not in RARER:
            now = _best(p.base)
        return p._replace(reading=now + hiragana(tail))
    if len(p.text) > 1 or _alone(out, i) or p.text in ("米", "金"):
        if p.text in CHOICES:
            return p._replace(reading=CHOICES[p.text](_near(out, i)))
        if p.text in READINGS:
            return p._replace(reading=READINGS[p.text])
    return p


def pieces(text: str) -> list[Piece]:
    with _lock:
        out = []
        for m in _tokenizer.tokenize(text):
            pos = m.part_of_speech()
            out.append(Piece(m.surface(), pos[0], pos[1], pos[4], pos[5], m.dictionary_form(),
                             m.normalized_form(), hiragana(m.reading_form()).replace("にっぽん", "にほん")))
    out = _split_numbers(out)
    i = 0
    while i < len(out):
        if out[i].text == "木の間":  # このま is only in poems
            noun = Piece("木", "名詞", "普通名詞", "*", "*", "木", "木", "き")
            out[i:i + 1] = [noun, Piece("の", "助詞", "格助詞", "*", "*", "の", "の", "の"), noun._replace(text="間", base="間", norm="間", reading="あいだ")]
        if mended := _mended(out, i):
            out[i:i + mended[0]] = mended[1]
        i += 1
    for i, p in enumerate(out):
        before, after = out[i - 1] if i else None, out[i + 1] if i + 1 < len(out) else None
        if p.text == "何":  # なん before a t, d or n sound: 何です, 何の; otherwise なに: 何を
            follows = after.reading[:1] if after else ""
            out[i] = p._replace(reading="なん" if follows and follows in "たちつてとだぢづでどなにぬねの" and after.text != "に" else "なに")
        elif p.reading == "きたる" and p.text == "来る" and not (after and after.sub == "数詞"):  # but 来る五月十日
            out[i] = p._replace(reading="くる")
        elif p.base in ("言う", "行く") and p.reading.startswith("ゆ"):
            out[i] = p._replace(reading="い" + p.reading[1:])
        elif p.text in DAYS and any(q.text in DAYS and mark.text in ("・", "、", "/", "／") for q, mark in (
                *zip(out[i + 2:i + 3], out[i + 1:i + 2]), *(zip(out[i - 2:i - 1], out[i - 1:i]) if i > 1 else ()))):
            out[i] = p._replace(reading=DAYS[p.text])
        elif before and before.sub == "固有名詞" and p.text in ("山", "家") and p.pos != "動詞" and before.text + p.text not in READINGS:
            out[i] = p._replace(reading={"山": "さん", "家": "け"}[p.text], pos="接尾辞")
        else:
            out[i] = _checked(out, i)
    i = 0
    while i < len(out):
        for n in range(min(8, len(out) - i), 1, -1):
            if fitted := _listed(out[i:i + n]):
                out[i:i + n] = fitted
                i += n - 1
                break
        i += 1
    return out
