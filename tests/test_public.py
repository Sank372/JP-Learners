import contextlib
import http.client
import io
import json
import threading
import time
import unittest
from unittest import mock
from urllib.parse import quote

from app import public
from app.public import EXAMPLE, MAX_CHARS, PER_MINUTE, Limits, PublicApp
from app.server import BadRequest, make_server
from app.translate import ApiError
from tests.sample import GEMMA_ANSWER as ANSWER
from tests.sample import SENTENCE, FakeSend, pieces

OTHER = "今日、一緒に映画を見に行かない？"


class LimitsTest(unittest.TestCase):
    def setUp(self):
        self.now = 86400 * 20000.0
        self.limits = Limits(per_day=8, clock=lambda: self.now)

    def test_day_and_minute(self):
        for _ in range(PER_MINUTE):
            self.limits.take("a")
        with self.assertRaisesRegex(BadRequest, "Wait a minute"):
            self.limits.take("a")
        self.limits.take("b")
        self.now += 60
        self.limits.take("a")
        self.limits.take("a")
        self.assertEqual(self.limits.left("a"), 0)
        self.now += 60
        with self.assertRaisesRegex(BadRequest, "today's 8 free"):
            self.limits.take("a")
        self.limits.give_back("a")
        self.limits.take("a")
        self.now += 86400
        self.assertEqual(self.limits.left("a"), 8)

    def test_who(self):
        self.assertEqual(Limits.who("203.0.113.7"), "203.0.113.7")
        self.assertEqual(Limits.who("2001:db8:1:2:3::4"), Limits.who("2001:db8:1:2:ffff::9"))
        self.assertNotEqual(Limits.who("2001:db8:1:2::1"), Limits.who("2001:db8:1:3::1"))
        self.assertEqual(Limits.who("nonsense, 1.2.3.4"), "unknown")


class PublicTest(unittest.TestCase):
    def start(self, respond=lambda body: pieces(ANSWER), per_day=30, header=""):
        self.send = FakeSend(respond)
        self.app = PublicApp(self.send, Limits(per_day))
        self.server = make_server(self.app, port=0, visitor_header=header)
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
        return response.status, json.loads(data) if "json" in kind and data else data

    def translate(self, text=SENTENCE, **headers):
        return self.ask("POST", "/api/translate", {"text": text}, headers)

    def test_answer(self):
        self.start()
        status, events = self.translate(OTHER)
        self.assertEqual(status, 200)
        self.assertIn("partial", events[0])
        self.assertEqual(events[-1]["done"]["result"]["natural"], ANSWER["natural"])
        self.assertEqual(events[-1]["done"]["left"], 29)

    def test_page_knows_it_is_public(self):
        self.start()
        self.assertIn(b"<html lang=\"en\" data-public>", self.ask("GET", "/?utm_source=x")[1])
        self.assertEqual(self.ask("HEAD", "/"), (200, b""))
        self.assertEqual(self.ask("GET", "/local.js")[0], 200)

    def test_nothing_personal_is_kept_or_served(self):
        self.start()
        self.translate(OTHER)
        for method, path in (("GET", "/api/history"), ("GET", "/api/cards"), ("POST", "/api/cards"), ("GET", "/api/due"),
                             ("GET", "/api/today"), ("DELETE", "/api/history/1"), ("GET", "/data/learner.db")):
            self.assertEqual(self.ask(method, path, {} if method == "POST" else None)[0], 404, path)
        self.assertNotIn(OTHER, repr(vars(self.app)))

    def test_example_is_asked_for_once_and_costs_visitors_nothing(self):
        self.start(per_day=1)
        self.translate(EXAMPLE)
        for _ in range(3):
            self.assertIn("done", self.translate(EXAMPLE)[1][-1])
        self.assertEqual(len(self.send.calls), 1)

    def test_daily_limit(self):
        self.start(per_day=1)
        self.translate(OTHER)
        status, answer = self.translate(OTHER)
        self.assertEqual(status, 429)
        self.assertIn("today's 1 free", answer["error"])
        self.assertEqual(self.ask("POST", "/api/words", {"text": OTHER})[0], 200)
        self.assertEqual(self.ask("GET", "/api/kanji/" + quote("映"))[1]["stroke_count"], 9)

    def test_each_visitor_has_their_own_limit(self):
        self.start(per_day=1, header="CF-Connecting-IP")
        self.assertEqual(self.translate(OTHER, **{"CF-Connecting-IP": "203.0.113.1"})[0], 200)
        self.assertEqual(self.translate(OTHER, **{"CF-Connecting-IP": "203.0.113.2"})[0], 200)
        # Making up another header doesn't help.
        self.assertEqual(self.translate(OTHER, **{"CF-Connecting-IP": "203.0.113.1", "X-Forwarded-For": "9.9.9.9"})[0], 429)

    def test_failed_answers_are_not_counted(self):
        def fail(body):
            raise ApiError("quota_exceeded", "used up 日本")
        self.start(fail)
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            _, events = self.translate(OTHER)
        self.assertIn("run out for everyone", events[-1]["error"])
        self.assertEqual(self.app.limits.left("127.0.0.1"), 30)
        self.assertIn("quota_exceeded", log.getvalue())
        self.assertNotIn("映画", log.getvalue())

    def test_long_text(self):
        self.start()
        self.assertEqual(self.translate("あ" * (MAX_CHARS + 1))[0], 400)
        self.assertEqual(self.ask("POST", "/api/words", {"text": "あ" * (MAX_CHARS + 1)})[0], 200)
        self.assertEqual(self.app.limits.left("127.0.0.1"), 30)

    def test_too_many_at_once(self):
        gate = threading.Event()
        self.start(lambda body: (gate.wait(5), pieces(ANSWER))[1])
        for _ in range(6):
            self.app._slots.acquire()
        self.assertIn("Many people", self.translate(OTHER)[1][-1]["error"])
        self.assertEqual(self.app.limits.left("127.0.0.1"), 30)
        for _ in range(6):
            self.app._slots.release()

    def test_answer_stops_when_the_visitor_leaves(self):
        sent = []

        def slowly(body):
            for piece in pieces(ANSWER, 2):
                time.sleep(0.005)
                sent.append(piece)
                yield piece
        self.start(slowly)
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        con.request("POST", "/api/translate", json.dumps({"text": OTHER}))
        response = con.getresponse()
        response.readline()
        response.close()
        con.close()
        for _ in range(100):
            time.sleep(0.02)
            if self.app._slots._value == 6:
                break
        self.assertEqual(self.app._slots._value, 6)
        self.assertLess(len(sent), len(pieces(ANSWER, 2)))

    def test_only_its_own_page_may_ask(self):
        self.start()
        self.assertEqual(self.translate(OTHER, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.translate(OTHER, Origin="null")[0], 403)
        self.assertEqual(self.translate(OTHER, Host="words.example", Origin="https://words.example")[0], 200)
        self.assertEqual(len(self.send.calls), 1)


class StartTest(unittest.TestCase):
    """Where it listens: this computer only, unless it runs on the host."""

    def listens(self, **settings):
        settings |= {"CLOUDFLARE_ACCOUNT_ID": "a" * 32, "CLOUDFLARE_API_TOKEN": "t" * 40}
        with (mock.patch.dict("os.environ", settings, clear=True), mock.patch.object(public, "make_server") as make,
              contextlib.redirect_stdout(io.StringIO()) as out):
            public.main()
        self.assertNotIn("t" * 40, out.getvalue())
        return make.call_args.args[1:]

    def test_address(self):
        self.assertEqual(self.listens(), (8430,))
        self.assertEqual(self.listens(RENDER="true", PORT="10000"), (10000, "0.0.0.0", "CF-Connecting-IP"))

    def test_settings_are_needed(self):
        with (mock.patch.dict("os.environ", {}, clear=True), mock.patch("sys.stdin", io.StringIO()),
              self.assertRaises(SystemExit)):
            public.main()


if __name__ == "__main__":
    unittest.main()
