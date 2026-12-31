"""A made-up Gemini answer and a fake sender, so tests use none of the free limit."""
import json

SENTENCE = "明日、一緒に映画を見に行かない？"

ANSWER = {
    "natural": "Want to go see a movie together tomorrow?",
    "tone": "casual",
    "tone_note": "A light, friendly invitation between people who know each other.",
    "warning": "To someone senior this sounds too familiar.",
    "correction": "",
    "words": [
        {"reading": "あした", "meaning": "tomorrow"},
        {"reading": "いっしょに", "meaning": "together"},
        {"reading": "えいが", "meaning": "movie"},
        {"reading": "を", "meaning": "marks the movie"},
        {"reading": "みにいかない", "meaning": "won’t you go see"},
    ],
    "alternatives": [
        {"tone": "polite", "japanese": "明日、一緒に映画を見に行きませんか？", "note": "Safe with most people."},
        {"tone": "rough", "japanese": "明日、映画見に行こうぜ。", "note": "Close friends only."},
    ],
    "grammar": [
        {"form": "～ない？", "note": "A negative question is a soft invitation, like “won’t you…?”"},
        {"form": "見に行く", "note": "Verb stem + に + 行く means “go in order to do”."},
        {"form": "を", "note": "Marks what is being watched."},
    ],
    "say_to": [
        {"who": "friend", "ok": "yes", "note": "Exactly how friends invite each other."},
        {"who": "teacher", "ok": "no", "note": "Too familiar."},
        {"who": "boss", "ok": "no", "note": "Use the formal version."},
        {"who": "stranger", "ok": "careful", "note": "Only if you’re already chatting casually."},
    ],
    "unsure": ["明日 can also be read あす, which is more formal. I assumed あした."],
}


# Gemma 4 is also asked for the whole corrected sentence, just before the correction.
_FIELDS = list(ANSWER.items())
GEMMA_ANSWER = dict([*_FIELDS[:4], ("corrected", ""), *_FIELDS[4:]])


def pieces(answer=ANSWER, size=7):
    """The answer in small fragments, the way Gemini sends it."""
    text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
    return [text[i:i + size] for i in range(0, len(text), size)]


class FakeSend:
    """Stands in for ask_gemini. `respond` takes the request and returns fragments, or raises."""

    def __init__(self, respond=lambda body: pieces()):
        self.calls = []
        self._respond = respond

    def __call__(self, body):
        self.calls.append(body)
        yield from self._respond(body)
