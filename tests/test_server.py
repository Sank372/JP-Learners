import http.client
import json
import threading
import time
import unittest
from urllib.parse import quote

from app.server import App, make_server
from app.store import Store
from app.translate import QUICK, ApiError
from tests.sample import ANSWER, SENTENCE, FakeSend, pieces

ASK = {"text": SENTENCE, "model": "gemini-helium"}


class ServerTest(unittest.TestCase):
    def start(self, send=None):
        self.send = send or FakeSend()
        self.app = App(Store(":memory:"), self.send)
        self.server = make_server(self.app, port=0)
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, method, path, body=None, headers=None):
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        con.request(method, path, None if body is None else json.dumps(body), headers or {})
        response = con.getresponse()
        data = response.read()
        con.close()
        kind = response.headers["Content-Type"]
        if "ndjson" in kind:
            return response.status, [json.loads(line) for line in data.splitlines()]
        return response.status, json.loads(data) if "json" in kind else data

    def test_answer_is_streamed_and_kept(self):
        self.start()
        ask = ASK | {"model": QUICK}
        status, first = self.ask("POST", "/api/translate", ask)
        self.assertEqual(status, 200)
        self.assertIn("partial", first[0])
        self.assertTrue(first[-1]["done"]["new"])
        self.assertEqual(first[-1]["done"]["result"]["natural"], ANSWER["natural"])
        _, second = self.ask("POST", "/api/translate", ask | {"text": f"  {SENTENCE}\n"})
        self.assertEqual([list(e) for e in second], [["done"]])
        self.assertFalse(second[0]["done"]["new"])
        self.assertEqual(len(self.send.calls), 1)
        self.assertEqual(self.ask("GET", "/api/today")[1]["requests"], 1)

    def slow_careful(self, careful):
        """The quick model answers at once; `careful` decides what the other does, later."""
        def respond(body):
            if body["model"] == QUICK:
                return pieces(ANSWER | {"natural": "Quick"})
            time.sleep(0.1)
            return careful()
        self.start(FakeSend(respond))

    def test_quick_answer_first_then_the_careful_one(self):
        self.slow_careful(lambda: pieces(ANSWER | {"natural": "Careful"}))
        _, events = self.ask("POST", "/api/translate", ASK)
        self.assertEqual([k for e in events for k in e if k != "partial"], ["quick", "done"])
        self.assertEqual(events[-1]["done"]["result"]["natural"], "Careful")
        self.assertEqual([h["natural"] for h in self.ask("GET", "/api/history")[1]], ["Careful"])

    def test_quick_answer_stays_when_the_careful_model_is_busy(self):
        def busy():
            raise ApiError("service_unavailable")
        self.slow_careful(busy)
        _, events = self.ask("POST", "/api/translate", ASK)
        self.assertIn("busy", events[-1]["kept"])
        self.assertEqual([h["natural"] for h in self.ask("GET", "/api/history")[1]], ["Quick"])
        # Asking again shows the kept answer at once and only tries the careful model.
        _, again = self.ask("POST", "/api/translate", ASK)
        self.assertEqual([list(e)[0] for e in again], ["quick", "kept"])
        self.assertEqual(len(self.send.calls), 3)

    def test_careful_answer_when_the_quick_model_fails(self):
        def respond(body):
            if body["model"] == QUICK:
                raise ApiError("quota_exceeded")
            return pieces()
        self.start(FakeSend(respond))
        self.assertIn("done", self.ask("POST", "/api/translate", ASK)[1][-1])

    def test_words_need_no_request(self):
        self.start()
        _, words = self.ask("POST", "/api/words", {"text": SENTENCE})
        self.assertEqual([w["text"] for w in words], ["明日", "一緒に", "映画", "を", "見に行かない"])
        self.assertEqual(len(words), len(ANSWER["words"]))
        self.assertEqual(self.send.calls, [])

    def test_double_click_is_sent_once(self):
        self.start(FakeSend(lambda body: (time.sleep(0.1), pieces())[1]))
        threads = [threading.Thread(target=self.ask, args=("POST", "/api/translate", ASK)) for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(c["model"] for c in self.send.calls), [QUICK, "gemini-helium"])

    def test_answer_is_kept_when_the_page_goes_away(self):
        self.start(FakeSend(lambda body: ((time.sleep(0.002), p)[1] for p in pieces())))
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        con.request("POST", "/api/translate", json.dumps(ASK))
        response = con.getresponse()
        response.readline()
        response.close()
        con.close()
        for _ in range(200):
            if self.app.store.find(SENTENCE, "gemini-helium"):
                break
            time.sleep(0.02)
        self.assertTrue(self.app.store.find(SENTENCE, "gemini-helium"))

    def test_bad_text_is_never_sent(self):
        self.start()
        for text in ("", "  \n", "あ" * 501, None, 5):
            self.assertEqual(self.ask("POST", "/api/translate", ASK | {"text": text})[0], 400)
        self.assertEqual(self.ask("POST", "/api/translate", ASK | {"model": "gpt"})[0], 400)
        self.assertEqual(self.ask("POST", "/api/translate", [])[0], 400)
        self.assertEqual(self.send.calls, [])

    def test_no_key(self):
        def fail(body):
            raise ApiError("no_key")
        self.start(FakeSend(fail))
        _, events = self.ask("POST", "/api/translate", ASK)
        self.assertIn("./connect", events[-1]["error"])
        self.assertEqual(self.ask("GET", "/api/history")[1], [])

    def test_other_sites_are_refused(self):
        self.start()
        port = self.server.server_port
        for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"},
                        {"Host": f"evil.example:{port}"}):
            self.assertEqual(self.ask("POST", "/api/translate", ASK, headers)[0], 403)
        self.assertEqual(self.send.calls, [])
        own = {"Origin": f"http://127.0.0.1:{port}"}
        self.assertEqual(self.ask("POST", "/api/translate", ASK, own)[0], 200)

    def test_only_the_page_files_are_served(self):
        self.start()
        self.assertEqual(self.ask("GET", "/")[0], 200)
        for path in ("/../app/server.py", "/data/learner.db", "/..%2fapp%2fserver.py", "/api/nope"):
            self.assertEqual(self.ask("GET", path)[0], 404)

    def test_kanji(self):
        self.start()
        self.assertEqual(self.ask("GET", "/api/kanji/" + quote("映"))[1]["stroke_count"], 9)
        self.assertEqual(self.ask("GET", "/api/kanji/" + quote("あ"))[0], 404)

    def test_cards(self):
        self.start()
        card = dict(kind="word", front="映画", reading="えいが", meaning="movie", sentence=SENTENCE)
        self.assertEqual(self.ask("POST", "/api/cards", card)[0], 200)
        self.assertEqual(self.ask("POST", "/api/cards", card | {"kind": "x"})[0], 400)
        [saved] = self.ask("GET", "/api/due")[1]
        path = f"/api/cards/{saved['id']}"
        self.assertEqual(self.ask("POST", path + "/answer", {"answer": "maybe"})[0], 400)
        self.ask("POST", path + "/answer", {"answer": "good"})
        self.assertEqual(self.ask("GET", "/api/due")[1], [])
        self.ask("DELETE", path)
        self.assertEqual(self.ask("GET", "/api/cards")[1], [])


if __name__ == "__main__":
    unittest.main()
