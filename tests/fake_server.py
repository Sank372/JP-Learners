"""The real app with a made-up answer, for trying the page for free: python -m tests.fake_server"""
import time

from app.server import App, make_server
from app.store import Store
from app.translate import QUICK, ApiError, is_japanese
from tests.sample import ANSWER, SENTENCE, FakeSend, pieces


def respond(body):
    """Timed like the real thing. Put "busy" or "fail" in the sentence to see those cases."""
    careful = body["model"] != QUICK
    time.sleep(6 if careful else 1)
    if "busy" in body["input"] and careful:
        raise ApiError("service_unavailable")
    if "fail" in body["input"]:
        raise ApiError("offline")
    answer = dict(ANSWER)
    if careful:
        answer |= {"natural": "Do you want to go see a movie with me tomorrow?",
                   "correction": "A made-up correction: 見に行かない is already natural here."}
    if not is_japanese(body["input"]):
        del answer["words"]
        answer = {"japanese": SENTENCE} | answer
    for piece in pieces(answer, 12):
        time.sleep(0.01)
        yield piece


if __name__ == "__main__":
    print("Fake translator at http://127.0.0.1:8421/")
    make_server(App(Store(":memory:"), FakeSend(respond)), 8421).serve_forever()
