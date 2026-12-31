import copy
import io
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from app import translate as module
from app.translate import MODELS, QUICK, ApiError, ask_gemini, explain, so_far, translate
from tests.sample import ANSWER, SENTENCE, FakeSend, pieces

MODEL = "gemini-helium"
WORDS = ["明日", "一緒に", "映画", "を", "見に行かない"]


def answer(respond, text=SENTENCE):
    return list(translate(text, WORDS, MODEL, FakeSend(respond)))


class TranslateTest(unittest.TestCase):
    def test_answer_grows(self):
        send = FakeSend()
        steps = list(translate(SENTENCE, WORDS, MODEL, send))
        self.assertEqual(steps[-1]["words"][1], {"reading": "いっしょに", "meaning": "together", "romaji": "isshoni"})
        self.assertEqual({k: v for k, v in steps[-1].items() if k != "words"},
                         {k: v for k, v in ANSWER.items() if k != "words"} | {"japanese": SENTENCE})
        self.assertTrue(steps[0]["natural"] and ANSWER["natural"].startswith(steps[0]["natural"]))
        self.assertGreater(len(steps), 50)
        self.assertEqual(json.loads(send.calls[0]["input"])["words"][0], "1. 明日")
        self.assertIs(send.calls[0]["store"], False)

    def test_english_asks_for_japanese_first(self):
        send = FakeSend(lambda body: pieces({"japanese": SENTENCE} | {k: v for k, v in ANSWER.items() if k != "words"}))
        self.assertEqual(list(translate("Movie tomorrow?", [], MODEL, send))[-1]["japanese"], SENTENCE)
        self.assertEqual(next(iter(send.calls[0]["response_format"]["schema"]["properties"])), "japanese")

    def test_word_count_mismatch_is_dropped(self):
        short = copy.deepcopy(ANSWER)
        short["words"].pop()
        self.assertEqual(answer(lambda b: pieces(short))[-1]["words"], [])

    def test_unusable_answers(self):
        for bad in ("", "{not json", "{}", "[]", '{"natural": 5}', json.dumps(ANSWER)[:-9],
                    ANSWER | {"tone": "sleepy"}, ANSWER | {"words": [{}]}):
            with self.assertRaises(ApiError) as caught:
                answer(lambda b: pieces(bad))
            self.assertEqual(caught.exception.code, "unreadable")

    def test_so_far(self):
        text = json.dumps({"a": 'x "q" \\ \n', "b": [{"c": "日本"}, {"c": ""}], "d": ["e", "f"]})  # with \\u escapes
        for end in range(len(text) + 1):
            self.assertIsInstance(so_far(text[:end]), dict)
        self.assertEqual(so_far(text), json.loads(text))
        self.assertEqual(so_far('{"a": "hel'), {"a": "hel"})
        self.assertEqual(so_far('{"a": "hello", "b'), {"a": "hello"})
        self.assertEqual(so_far('{"a": [{"b": "x"}, {"c": "y\\u30'), {"a": [{"b": "x"}, {"c": "y"}]})

    def test_errors_say_what_to_do(self):
        for code, words in {"no_key": "./connect", "authentication": "./connect",
                            "quota_exceeded": "another model", "rate_limit_exceeded": "Wait a minute",
                            "service_unavailable": "busy", "safety": "declined", "incomplete": "shorter",
                            "unreadable": "try again", "offline": "internet"}.items():
            self.assertIn(words, explain(ApiError(code, "raw")))

    def test_quick_is_a_real_choice(self):
        self.assertIn(QUICK, MODELS)


def events(*texts, status="completed"):
    """What Google streams, in its documented form."""
    sent = [{"event_type": "interaction.created", "interaction": {"id": "x"}},
            {"event_type": "step.start", "index": 0, "step": {"type": "thought", "summary": [{"type": "text", "text": "hmm"}]}},
            {"event_type": "step.delta", "index": 0, "delta": {"type": "thought_signature", "signature": "x"}},
            {"event_type": "step.start", "index": 1, "step": {"type": "model_output", "content": [{"type": "text", "text": texts[0]}]}},
            *({"event_type": "step.delta", "index": 1, "delta": {"type": "text", "text": t}} for t in texts[1:]),
            {"event_type": "interaction.completed", "interaction": {"status": status}}]
    return "".join(f"event: {e['event_type']}\ndata: {json.dumps(e)}\n\n" for e in sent).encode() + b"event: done\ndata: [DONE]\n\n"


class SendTest(unittest.TestCase):
    """The real sending code, against a stand-in for Google on this computer."""

    def setUp(self):
        self.answers, self.seen = [], []
        test = self

        class Google(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                test.seen.append((self.path, self.headers["x-goog-api-key"], json.loads(body)))
                status, data = test.answers.pop(0)
                self.send_response(status)
                self.end_headers()
                if data == "silence":
                    time.sleep(0.5)
                elif data == "keep-alives":
                    for _ in range(20):
                        self.wfile.write(b": still here\n\n")
                        self.wfile.flush()
                        time.sleep(0.03)
                else:
                    self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

            def log_message(self, *args):
                pass

            def handle_one_request(self):
                try:
                    super().handle_one_request()
                except OSError:
                    pass  # the test hung up first

        server = HTTPServer(("127.0.0.1", 0), Google)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for patch in (mock.patch.object(module, "API", f"http://127.0.0.1:{server.server_port}"),
                      mock.patch.object(module, "IDLE", 0.2),
                      mock.patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"})):
            patch.start()
            self.addCleanup(patch.stop)

    def code(self, *answers):
        self.answers[:] = answers
        with self.assertRaises(ApiError) as caught:
            list(ask_gemini({}, wait=0))
        return caught.exception.code

    def test_streams_only_the_answer(self):
        self.answers[:] = [(200, events("{", '"a": "日', '本"}'))]
        self.assertEqual(list(ask_gemini({"input": "x"})), ["{", '"a": "日', '本"}'])
        self.assertEqual(self.seen[0], ("/interactions", "test-key", {"input": "x"}))

    def test_error_codes(self):
        self.assertEqual(self.code((429, {"error": {"code": "quota_exceeded", "message": "m"}})), "quota_exceeded")
        self.assertEqual(self.code((401, {"error": {"code": 401, "message": "m"}})), "authentication")
        # What Google really sent for a bad key on 2026-12-31: a list, with a number for a code
        self.assertEqual(self.code((400, [{"error": {
            "code": 400, "message": "API key not valid. Please pass a valid API key.",
            "status": "INVALID_ARGUMENT"}}])), "authentication")
        self.assertEqual(self.code((429, [{"error": {"code": 429, "message": "m", "details": [
            {"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}}])),
            "quota_exceeded")
        self.assertEqual(self.code((200, b'data: {"event_type": "error", "error": {"code": "safety", "message": "m"}}\n\n')), "safety")
        self.assertEqual(self.code((200, events("{", status="incomplete"))), "incomplete")
        self.assertEqual(self.code((200, b"data: {broken\n\n")), "unreadable")
        self.assertEqual(self.code((200, b"")), "api_error")

    def test_gives_up_when_nothing_comes(self):
        self.assertEqual(self.code((200, "silence")), "deadline_exceeded")
        self.assertEqual(self.code((200, "keep-alives")), "deadline_exceeded")

    def test_retries_once_when_overloaded(self):
        busy = (503, b"<html>down</html>")
        self.answers[:] = [busy, (200, events("ok"))]
        self.assertEqual(list(ask_gemini({}, wait=0)), ["ok"])
        self.assertEqual(self.code(busy, busy, busy), "service_unavailable")
        self.assertEqual(len(self.answers), 1)


class KeyTest(unittest.TestCase):
    def test_connect_saves_a_private_file(self):
        import tempfile
        from pathlib import Path

        from app import connect
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / "config" / "gemini-key"
            with mock.patch.object(connect, "KEY_FILE", path), mock.patch.object(module, "KEY_FILE", path), \
                    mock.patch.dict("os.environ", {"GEMINI_API_KEY": ""}), \
                    mock.patch("sys.stdout", io.StringIO()) as printed:
                with self.assertRaises(ApiError):
                    module.read_key()
                with mock.patch("getpass.getpass", return_value=" secret-key \n"), \
                        mock.patch.object(connect, "call", return_value={}):
                    connect.main()
                self.assertEqual(module.read_key(), "secret-key")
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                self.assertNotIn("secret-key", printed.getvalue())
                with mock.patch("getpass.getpass", return_value="wrong"), \
                        mock.patch.object(connect, "call", side_effect=ApiError("authentication")):
                    with self.assertRaises(SystemExit):
                        connect.main()
                self.assertEqual(module.read_key(), "secret-key")


if __name__ == "__main__":
    unittest.main()
