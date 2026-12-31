import unittest

from app.kanji import lookup


class KanjiTest(unittest.TestCase):
    def test_known_kanji(self):
        k = lookup("映")
        self.assertIn("reflect", k["meanings"])
        self.assertIn("エイ", k["on"])
        self.assertEqual(k["stroke_count"], 9)
        self.assertEqual(len(k["strokes"]), 9)
        self.assertTrue(k["strokes"][0].startswith("M12.77,28.5"))

    def test_not_a_single_kanji(self):
        for text in ("あ", "", "映画", "'"):
            self.assertIsNone(lookup(text))


if __name__ == "__main__":
    unittest.main()
