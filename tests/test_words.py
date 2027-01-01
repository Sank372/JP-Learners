import unittest

from app.kana import romaji
from app.words import split


def words(text):
    return [w["text"] for w in split(text)]


def word(text, which):
    return next(w for w in split(text) if w["text"] == which)


class SplitTest(unittest.TestCase):
    def test_joins_back_exactly(self):
        for text in ("授業しているうちに、宿題を完成した。", "「もう食べられなかった」と彼は言っていました。", "Pythonで 3時に\n作った！？",
                     "（笑）そうですね…", "ｱｲｽ食べたい", "😀 猫", "…。", "", "hello", "ーーー", "々", "𠮟る"):
            made = split(text)
            if made:
                self.assertEqual("".join(w["before"] + w["text"] + w["after"] for w in made), text)

    def test_splits(self):
        for text in ("授業している/うちに/宿題/を/完成した", "明日/一緒に/映画/を/見に行かない", "お母さん/に/叱られたくない",
                     "雨/が/降っても/行く/つもり/です", "今日/は/暑いです/ね", "そう/かもしれません", "日本/に/行った/ことがあります/か",
                     "勉強しなければならない", "3時/に/駅/で/会おう", "うち/に/帰る", "静かに/してください", "どう/した/の", "よろしくお願いします", "医者/ではありません", "食べてはいけません", "雨/だ/そうです",
                     "僕/は/いつも/横向き/で/寝る", "誰でも/いい", "どこか/へ/行く", "いつ/です/か", "いくつか/の/問題", "学校/に/いく/か/迷う", "何/と/言いました/か"):
            self.assertEqual("/".join(words(text.replace("/", ""))), text)

    def test_what(self):
        for text, reading in (("何をしますか", "なに"), ("何が好き", "なに"), ("何ですか", "なん"), ("何の本", "なん"), ("何と言う", "なん"),
                              ("何か食べたい", "なにか"), ("何も分からない", "なにも"), ("何時に帰る", "なんじ"), ("何人いますか", "なんにん")):
            self.assertEqual(split(text)[0]["reading"], reading, text)

    def test_endings(self):
        self.assertEqual(word("食べられなかった", "食べられなかった")["adds"], ["passive or can", "not", "past"])
        self.assertEqual(word("勉強しなければならない", "勉強しなければならない")["adds"], ["must"])
        self.assertEqual(word("寒くなかったです", "寒くなかったです")["adds"], ["not", "past", "polite"])
        for text, adds in (("行かなくてもいい", ["don’t have to"]), ("食べちゃだめ", ["must not"]), ("食べずに", ["without doing"]),
                           ("入ってもいい", ["may; it’s OK to"]), ("結婚している", ["in that state"]), ("食べている", ["ongoing"])):
            self.assertEqual(word(text, text)["adds"], adds, text)
        self.assertEqual(word("ピアノが弾ける", "弾ける")["reading"], "ひける")
        self.assertEqual(word("嘘をついている", "ついている")["gloss"], "to tell (a lie)")
        self.assertEqual(word("美味しそうだった", "美味しそうだった")["adds"], ["looks like", "past"])

    def test_dictionary_facts(self):
        for text, which, base, reading, base_reading, gloss in (
                ("明日行く", "明日", "明日", "あした", "あした", "tomorrow"),
                ("映画を見た", "見た", "見る", "みた", "みる", "to see"),
                ("宿題を完成した", "完成した", "完成する", "かんせいした", "かんせいする", "to complete"),
                ("若いうちに遊ぶ", "うちに", "うちに", "うちに", "うちに", "while"),
                ("いいと思う", "と", "と", "と", "と", "that (what is said"),
                ("猫と犬", "と", "と", "と", "と", "with, and"),
                ("すみません", "すみません", "すみません", "すみません", "すみません", "excuse me"),
                ("日本語が好き", "日本語", "日本語", "にほんご", "にほんご", "Japanese"),
                ("食べてから出た", "から", "から", "から", "から", "after"),
                ("行けたら行く", "行けたら", "行く", "いけたら", "いく", "to go"),
                ("行ったことがある", "ことがある", "ことがある", "ことがある", "ことがある", "have done"),
                ("聞きたいことがある", "こと", "こと", "こと", "こと", "thing"),
                ("高いが買う", "が", "が", "が", "が", "but"),
                ("お母さん", "お母さん", "お母さん", "おかあさん", "おかあさん", "mother"),
                ("田中です", "田中", "田中", "たなか", "たなか", "(a name)"),
                ("3時に", "3時", "3時", "さんじ", "さんじ", "3 o’clock")):
            w = word(text, which)
            self.assertEqual((w["base"], w["reading"], w["base_reading"]), (base, reading, base_reading))
            self.assertIn(gloss, w["gloss"])

    def test_romaji(self):
        for kana, expected in (("とうきょう", "tōkyō"), ("きって", "kitte"), ("まっちゃ", "matcha"), ("しんや", "shin'ya"),
                               ("メール", "mēru"), ("おかあさん", "okāsan"), ("いこう", "ikō")):
            self.assertEqual(romaji(kana), expected)
        self.assertEqual(word("そう思う", "思う")["romaji"], "omou")
        self.assertEqual(word("私は", "は")["romaji"], "wa")
        self.assertEqual(word("授業している", "授業している")["romaji"], "jugyō shite iru")
        self.assertEqual(word("待ってください", "待ってください")["romaji"], "matte kudasai")


if __name__ == "__main__":
    unittest.main()
