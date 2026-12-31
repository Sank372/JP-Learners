"""The real app with a made-up answer, for trying the page for free: python -m tests.fake_server
Add "public" for the version made for a public website."""
import sys
import time

from app.public import Limits, PublicApp
from app.server import App, make_server
from app.store import Store
from app.translate import QUICK, ApiError, is_japanese
from tests.sample import ANSWER, GEMMA_ANSWER, SENTENCE, FakeSend, pieces


def respond(body):
    """Timed like the real thing. Put "busy" or "fail" in the sentence to see those cases."""
    careful = body["model"] != QUICK
    time.sleep(6 if careful else 1)
    if "busy" in body["input"] and careful:
        raise ApiError("service_unavailable")
    if "fail" in body["input"]:
        raise ApiError("offline")
    public = "corrected" in body["response_format"]["schema"]["properties"]
    answer = dict(GEMMA_ANSWER if public else ANSWER)
    if careful:
        answer |= {"natural": "Do you want to go see a movie with me tomorrow?",
                   "correction": "A made-up correction: 見に行かない is already natural here."}
    if not is_japanese(body["input"]):
        del answer["words"]
        answer = {"japanese": SENTENCE} | answer
    elif public:
        answer |= {"corrected": "明日、いっしょに映画を見に行かない？", "correction": "A made-up correction."}
    for piece in pieces(answer, 12):
        time.sleep(0.01)
        yield piece


if __name__ == "__main__":
    public = "public" in sys.argv
    app = PublicApp(FakeSend(respond), Limits(per_day=7)) if public else App(Store(":memory:"), FakeSend(respond))
    port = 8431 if public else 8421
    print(f"Fake translator at http://127.0.0.1:{port}/")
    make_server(app, port).serve_forever()
