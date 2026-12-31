import sqlite3
import tempfile
import unittest
from datetime import date, timedelta

from app.translate import QUICK
from app.store import Store, next_gap
from tests.sample import ANSWER


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.now = date(2027, 1, 30)
        self.store = Store(":memory:", today=lambda: self.now)

    def test_gaps(self):
        self.assertEqual([next_gap(i, "good") for i in (0, 1, 3, 300)], [1, 3, 8, 365])
        self.assertEqual([next_gap(i, "easy") for i in (0, 4)], [4, 16])
        self.assertEqual(next_gap(40, "again"), 0)

    def test_review(self):
        self.store.add_card("word", "映画", "えいが", "movie", "映画を見る")
        self.store.add_card("word", "映画", "えいが", "movie", "another sentence")
        [card] = self.store.due()
        self.assertEqual(card["sentence"], "映画を見る")
        self.store.answer(card["id"], "again")
        self.assertEqual(len(self.store.due()), 1)
        self.store.answer(card["id"], "good")
        self.assertEqual(self.store.due(), [])
        self.now += timedelta(days=1)
        self.assertEqual(len(self.store.due()), 1)

    def test_again_goes_to_the_back(self):
        for front in ("一", "二", "三"):
            self.store.add_card("kanji", front, "", "", "")
        for expected in ("一", "二", "三", "一"):
            card = self.store.due()[0]
            self.assertEqual(card["front"], expected)
            self.store.answer(card["id"], "again")

    def test_daily_count_survives_deleting_history(self):
        entry = self.store.save("a", "m", ANSWER)
        self.store.add_request("m")
        self.store.delete(entry["id"])
        self.assertEqual(self.store.history(), [])
        self.assertEqual(self.store.requests_today(), 1)
        self.now += timedelta(days=1)
        self.assertEqual(self.store.requests_today(), 0)


    def test_one_answer_for_each_sentence(self):
        self.store.save("a", QUICK, {"natural": "quick"})
        self.assertIsNone(self.store.find("a", "gemini-helium"))
        self.store.save("a", "gemini-helium", {"natural": "careful"})
        self.assertEqual(self.store.find("a", QUICK)["result"], {"natural": "careful"})
        self.assertEqual(len(self.store.history()), 1)

    def test_opens_a_database_from_the_first_version(self):
        with tempfile.TemporaryDirectory() as folder:
            path = f"{folder}/learner.db"
            old = sqlite3.connect(path)
            old.execute("CREATE TABLE history (id INTEGER PRIMARY KEY, text TEXT NOT NULL, model TEXT NOT NULL, "
                        "result TEXT NOT NULL, reliable INTEGER NOT NULL, created TEXT NOT NULL, UNIQUE (text, model))")
            old.execute("INSERT INTO history VALUES (1, 'a', 'm', '{\"natural\": \"kept\"}', 1, '2026-12-31')")
            old.commit()
            old.close()
            for _ in range(2):
                store = Store(path)
                self.assertEqual(store.find("a", "m")["result"], {"natural": "kept"})
            store.save("b", "m", ANSWER)
            self.assertEqual(len(store.history()), 2)


if __name__ == "__main__":
    unittest.main()
