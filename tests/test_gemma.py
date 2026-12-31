import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from app import gemma
from app.gemma import ask_gemma, explain_sentence
from app.translate import ApiError
from app.words import ending
from tests.sample import GEMMA_ANSWER as ANSWER
from tests.sample import SENTENCE, FakeSend, pieces

WORDS = ["明日", "一緒に", "映画", "を", "見に行かない"]


def answers(*all_answers):
    """A sender that gives these answers in turn."""
    left = list(all_answers)
    return FakeSend(lambda body: pieces(left.pop(0)))


class ExplainTest(unittest.TestCase):
    def explain(self, send, text=SENTENCE, words=WORDS):
        return list(explain_sentence(text, words, send))

    def test_good_answer_is_asked_for_once(self):
        send = answers(ANSWER)
        self.assertEqual(self.explain(send)[-1]["natural"], ANSWER["natural"])
        self.assertEqual(len(send.calls), 1)
        self.assertNotIn("Your last answer", send.calls[0]["system_instruction"])

    def test_no_formal_suggestions_are_asked_for(self):
        send = answers(ANSWER)
        self.explain(send)
        schema = send.calls[0]["response_format"]["schema"]["properties"]
        self.assertEqual(schema["alternatives"]["items"]["properties"]["tone"]["enum"], ["rough", "casual", "polite"])
        self.assertIn("formal", schema["tone"]["enum"])

    def test_japanese_in_the_english_is_sent_back_and_never_shown(self):
        send = answers(ANSWER | {"natural": "明日、映画に行きませんか。"}, ANSWER)
        shown = self.explain(send)
        self.assertEqual(shown[-1]["natural"], ANSWER["natural"])
        self.assertFalse([a for a in shown if "明" in a.get("natural", "")])
        self.assertIn("`natural` was in Japanese", send.calls[1]["system_instruction"])
        with self.assertRaises(ApiError) as e:
            self.explain(answers(*[ANSWER | {"natural": "日本語です"}] * 2))
        self.assertEqual(e.exception.code, "unreadable")

    def test_a_quoted_japanese_word_is_fine(self):
        send = answers(ANSWER | {"natural": "What does 猫 mean?"})
        self.explain(send)
        self.assertEqual(len(send.calls), 1)

    def test_tone_that_does_not_fit_the_ending(self):
        send = answers(ANSWER | {"tone": "polite"}, ANSWER)
        self.assertEqual(self.explain(send)[-1]["tone"], "casual")
        self.assertEqual(len(send.calls), 2)
        # If it insists, the ending decides.
        shown = self.explain(answers(*[ANSWER | {"tone": "polite"}] * 2))
        self.assertEqual({a["tone"] for a in shown if "tone_note" in a}, {"casual"})

    def test_broken_answer_is_asked_for_once_more(self):
        send = answers("Sorry, no", ANSWER)
        self.assertEqual(self.explain(send)[-1]["tone"], "casual")
        with self.assertRaises(ApiError):
            self.explain(answers("{", "{"))

    def test_english_sentence(self):
        answer = {"japanese": "映画を見に行きませんか。"} | ANSWER | {"tone": "casual"}
        del answer["words"], answer["corrected"]
        send = answers(answer, answer | {"tone": "polite"})
        self.assertEqual(self.explain(send, "Shall we see a movie?", [])[-1]["tone"], "polite")

    def test_suggestions_do_not_repeat_the_mistake(self):
        """What Gemma 4 really answered: the first casual one still has the learner's ある."""
        text, right = "猫が椅子の上にあります。", "猫が椅子の上にいます。"
        answer = ANSWER | {"tone": "polite", "corrected": right, "correction": "Use いる for living things.", "alternatives": [
            {"tone": "casual", "japanese": "猫が椅子の上にある。", "note": "Used with friends or family."},
            {"tone": "casual", "japanese": "猫が椅子の上にいる。", "note": "Corrected version for casual speech."}]}
        shown = self.explain(answers(answer), text, ["猫", "が", "椅子", "の", "上", "に", "あります"])
        self.assertEqual([a["japanese"] for a in shown[-1]["alternatives"]], ["猫が椅子の上にいる。"])
        self.assertEqual(shown[-1]["correction"], f"{right} Use いる for living things.")
        self.assertFalse([a for a in shown if "corrected" in a])
        self.assertNotIn("猫が椅子の上にある。", [x["japanese"] for a in shown for x in a.get("alternatives", []) if x.get("note")])

    def test_first_suggestion_for_each_tone(self):
        """What Gemma 4 really answered for a sentence about students."""
        answer = ANSWER | {"alternatives": [
            {"tone": "polite", "japanese": "教室に学生が三人います。", "note": "Standard polite way to say it."},
            {"tone": "polite", "japanese": "教室には学生が三人いらっしゃいます。", "note": "Extremely respectful."}]}
        shown = self.explain(answers(answer))
        self.assertEqual([a["japanese"] for a in shown[-1]["alternatives"]], ["教室に学生が三人います。"])

    def test_corrected_sentence_is_not_said_twice(self):
        answer = ANSWER | {"corrected": "映画を見た。", "correction": "Say 映画を見た。 It is in the past."}
        self.assertEqual(self.explain(answers(answer))[-1]["correction"], answer["correction"])
        # A change of ending keeps the same verb, so its suggestions stay.
        self.assertEqual(len(self.explain(answers(ANSWER | {"corrected": "明日、映画を見に行かない？"}))[-1]["alternatives"]), 2)

    def test_endings(self):
        for text, how in {"食べた。": "plain", "学生だ": "plain", "行くよね？": "plain", "食べました。": "polite",
                          "いいですか": "polite", "降るかもしれません。": "polite", "待ってください": "polite",
                          "おはよう": "", "おやすみなさい": "", "私は学生だ。静かにしてください。": "", "…": ""}.items():
            self.assertEqual(ending(text), how, text)


class AskGemmaTest(unittest.TestCase):
    """Against a pretend Cloudflare on this computer."""

    def ask(self, status, body):
        seen = {}

        class Cloudflare(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.update(path=self.path, token=self.headers["Authorization"],
                            body=json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(status)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Cloudflare)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with mock.patch.object(gemma, "API", f"http://127.0.0.1:{server.server_port}/accounts"):
            text = "".join(ask_gemma("abc", "secret")({
                "system_instruction": "Explain.", "input": "{}", "response_format": {"schema": {"type": "object"}}}))
        return text, seen

    @staticmethod
    def stream(*events):
        return b"".join(b"data: " + json.dumps(e).encode() + b"\n\n" for e in events) + b"data: [DONE]\n\n"

    def test_text_arrives(self):
        text, seen = self.ask(200, self.stream(
            {"choices": [{"delta": {"role": "assistant", "content": None}}]},
            {"choices": [{"delta": {"content": "{\"a\""}}]}, {"choices": [{"delta": {"content": ": 1}"}}]},
            {"choices": [{"delta": {}, "finish_reason": "stop"}]}, {"choices": [], "usage": {}}))
        self.assertEqual(text, '{"a": 1}')
        self.assertEqual(seen["path"], "/accounts/abc/ai/v1/chat/completions")
        self.assertEqual(seen["token"], "Bearer secret")
        self.assertFalse(seen["body"]["chat_template_kwargs"]["enable_thinking"])

    def test_errors(self):
        def body(code, message):
            return json.dumps({"errors": [{"code": code, "message": message}], "success": False}).encode()
        for status, answer, expected in (
                (429, body(3036, "You have used up your daily free allocation of 10,000 neurons."), "quota_exceeded"),
                (429, json.dumps({"error": {"message": "you have used up your daily free allocation"}}).encode(), "quota_exceeded"),
                (429, body(3040, "Capacity temporarily exceeded"), "service_unavailable"),
                (401, body(10000, "Authentication error"), "authentication"),
                (400, body(5007, "No such model"), "refused"),
                (502, b"<html>", "service_unavailable"),
                (200, self.stream({"choices": [{"delta": {"content": "{"}, "finish_reason": "length"}]}), "incomplete"),
                (200, b"data: {broken\n\n", "unreadable")):
            with self.assertRaises(ApiError) as e:
                self.ask(status, answer)
            self.assertEqual(e.exception.code, expected)
            self.assertTrue(gemma.explain(e.exception))


if __name__ == "__main__":
    unittest.main()
