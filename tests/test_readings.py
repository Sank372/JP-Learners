import re
import unittest
from pathlib import Path

from app.counting import count_text, value
from app.words import split

WEB = Path(__file__).resolve().parent.parent / "web"


def readings(text):
    return " ".join(w["reading"] for w in split(text))


def word(text, which):
    return next(w for w in split(text) if w["text"] == which)


class ReadingsTest(unittest.TestCase):
    def test_counters(self):
        for number, counter, expected in (
                ("四", "月", "しがつ"), ("9", "月", "くがつ"), ("九", "時", "くじ"), ("4", "時", "よじ"), ("七", "時", "しちじ"),
                ("10", "人", "じゅうにん"), ("4", "人", "よにん"), ("二", "人", "ふたり"), ("20", "日", "はつか"), ("14", "日", "じゅうよっか"),
                ("10", "分", "じゅっぷん"), ("四", "分", "よんぷん"), ("三", "本", "さんぼん"), ("6", "本", "ろっぽん"), ("百", "本", "ひゃっぽん"),
                ("三", "階", "さんがい"), ("8", "歳", "はっさい"), ("二十", "歳", "はたち"), ("1", "週間", "いっしゅうかん"), ("六", "か月", "ろっかげつ"),
                ("1,000", "円", "せんえん"), ("三千", "円", "さんぜんえん"), ("2026", "年", "にせんにじゅうろくねん"), ("3.5", "度", "さんてんごど"),
                ("何", "本", "なんぼん"), ("何", "分", "なんぷん"), ("何", "人", "なんにん")):
            self.assertEqual(count_text(number, counter), expected, number + counter)
        self.assertEqual([value(n) for n in ("二千二十六", "3万5千", "１０", "3.5")], [2026, 35000, 10, None])

    def test_numbers_in_sentences(self):
        for text, expected in (("10人います", "じゅうにん います"), ("店は九時に開きます", "みせ は くじ に あきます"), ("2026年4月10日", "にせんにじゅうろくねん しがつ とおか"),
                               ("四月一日", "しがつ ついたち"), ("二十分です", "にじゅっぷん です"), ("十分ほど待つ", "じゅっぷん ほど まつ"), ("もう十分です", "もう じゅうぶんです"),
                               ("三時間後に", "さんじかん ご に"), ("一日中", "いちにちじゅう"), ("一番好き", "いちばん すき"), ("三日月", "みかづき"), ("何時ですか", "なんじ です か")):
            self.assertEqual(readings(text), expected, text)

    def test_the_sentence_decides(self):
        for text, expected in (("窓が開いている", "まど が あいている"), ("本を開いて", "ほん を ひらいて"), ("花が開く", "はな が ひらく"), ("戸が開かれた", "と が ひらかれた"),
                               ("お腹が空いた", "おなか が すいた"), ("席が空いた", "せき が あいた"), ("このカレーは辛い", "この かれー は からい"), ("仕事が辛い", "しごと が つらい"),
                               ("市場で魚を買う", "いちば で さかな を かう"), ("絵を描く", "え を かく"), ("赤ちゃんを抱く", "あかちゃん を だく"), ("友達が言う", "ともだち が いう")):
            self.assertEqual(readings(text), expected, text)

    def test_honorific_verbs_are_one_word(self):
        w = word("少々お待ちください", "お待ちください")
        self.assertEqual((w["reading"], w["base"], w["base_reading"], w["adds"]), ("おまちください", "待つ", "まつ", ["please (polite)"]))
        self.assertEqual(word("お忙しいですか", "お忙しいです")["reading"], "おいそがしいです")

    def test_only_real_readings_are_offered(self):
        """The page takes the AI's reading only from this list, so an invented one never shows."""
        self.assertEqual([o["reading"] for o in word("見に行かない？", "見に行かない")["others"]], [])
        self.assertEqual([(o["reading"], o["base_reading"]) for o in word("窓が開いている", "開いている")["others"]], [("ひらいている", "ひらく")])
        self.assertIn("つらい", [o["reading"] for o in word("カレーが辛い", "辛い")["others"]])
        self.assertIn("others?.find", (WEB / "app.js").read_text())

    def test_readings_are_always_kana(self):
        for text in ("水を下さい", "駅までどうやって行けばいいですか", "090に電話", "3.5度", "五、六人", "第三", "三分の一"):
            for w in split(text):
                self.assertNotRegex(w["reading"] + w["base_reading"], r"[\u3400-\u9fff0-9]", text)

    def test_meanings(self):
        self.assertEqual(word("行くかもしれません", "かもしれません")["gloss"], "might")
        self.assertEqual(word("ありがとうございます", "ありがとうございます")["gloss"], "thank you (polite)")
        self.assertEqual(word("水をください", "ください")["gloss"], "please (give me)")
        self.assertEqual(word("何本ですか", "何本")["gloss"], "how many (long things)")


class StyleTest(unittest.TestCase):
    def test_colours_work_on_older_phones(self):
        """light-dark() and color-mix() made the card see-through there, over the sentence."""
        css = re.sub(r"/\*.*?\*/", "", (WEB / "style.css").read_text(), flags=re.S)
        self.assertNotRegex(css, r"light-dark\(|color-mix\(")


if __name__ == "__main__":
    unittest.main()
