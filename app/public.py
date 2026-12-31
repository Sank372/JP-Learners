"""The public website: python -m app.public

Anyone can use it, so it keeps no sentences and no accounts: history and flashcards stay in
each visitor's browser. Gemma 4 on Cloudflare writes the answers, within a daily limit for
each visitor.
"""
import getpass
import ipaddress
import os
import re
import sys
import threading
import time
from collections import Counter, defaultdict
from urllib.parse import unquote

from app.gemma import ask_gemma, explain, explain_sentence
from app.kanji import lookup
from app.server import BadRequest, make_server, read_text
from app.translate import ApiError
from app.words import split

PORT = 8430
MAX_CHARS = 150  # for an AI answer; a longer one would take much of the day's free amount
PER_DAY = 30     # AI answers for each visitor
PER_MINUTE = 6
LOOKUPS_PER_MINUTE = 300  # words and kanji, which cost nothing but the server's time
AT_ONCE = 6      # AI answers being written
# The page offers this one to everybody, so it is asked for once and then shared.
EXAMPLE = "明日、一緒に映画を見に行かない？"


class Limits:
    """How much each visitor has asked for. Kept in memory only, and forgotten every day."""

    def __init__(self, per_day: int = PER_DAY, clock=time.time):
        self.per_day = per_day
        self._clock = clock
        self._lock = threading.Lock()
        self._day = self._minute = None
        self._answers, self._recent, self._lookups = Counter(), Counter(), Counter()

    def _turn(self) -> None:
        now = self._clock()
        if (day := now // 86400) != self._day:  # midnight UTC, when Cloudflare starts a new day too
            self._day, self._answers = day, Counter()
        if (minute := now // 60) != self._minute:
            self._minute, self._recent, self._lookups = minute, Counter(), Counter()

    @staticmethod
    def who(address: str) -> str:
        """One name for each visitor. A home gets a whole block of IPv6 addresses, so that counts as one."""
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            return "unknown"
        return str(ip if ip.version == 4 else ipaddress.ip_network((ip, 64), strict=False))

    def lookup(self, visitor: str) -> None:
        with self._lock:
            self._turn()
            self._lookups[visitor] += 1
            if self._lookups[visitor] > LOOKUPS_PER_MINUTE:
                raise BadRequest("That's a lot of lookups. Wait a minute and try again.", 429)

    def take(self, visitor: str) -> None:
        with self._lock:
            self._turn()
            if self._answers[visitor] >= self.per_day:
                raise BadRequest(f"You've had today's {self.per_day} free AI answers. More come at midnight UTC. "
                                 "People on the same internet connection share them. Words, kanji and your cards "
                                 "still work.", 429)
            if self._recent[visitor] >= PER_MINUTE:
                raise BadRequest("That's a lot of sentences at once. Wait a minute and try again.", 429)
            self._answers[visitor] += 1
            self._recent[visitor] += 1

    def give_back(self, visitor: str) -> None:
        with self._lock:
            self._turn()
            self._answers[visitor] = max(0, self._answers[visitor] - 1)

    def left(self, visitor: str) -> int:
        with self._lock:
            self._turn()
            return self.per_day - self._answers[visitor]


class PublicApp:
    public = True

    def __init__(self, send, limits: Limits | None = None):
        self._send = send
        self.limits = limits or Limits()
        self._slots = threading.BoundedSemaphore(AT_ONCE)
        self._example = None

    def route(self, method: str, path: str, body: dict, visitor: str):
        visitor = self.limits.who(visitor)
        if method == "POST" and path == "/api/translate":
            return self.translate(body, visitor)
        if method == "POST" and path == "/api/words":
            self.limits.lookup(visitor)
            return split(read_text(body))
        if method == "GET" and path.startswith("/api/kanji/"):
            self.limits.lookup(visitor)
            if kanji := lookup(unquote(path.removeprefix("/api/kanji/"))):
                return kanji
        raise BadRequest("Not found.", 404)

    def translate(self, body: dict, visitor: str):
        """Check the request, then return the events to stream to the page."""
        text = read_text(body, MAX_CHARS)
        if text == EXAMPLE and self._example:
            return iter([{"done": self._example | {"left": self.limits.left(visitor)}}])
        self.limits.take(visitor)
        return self._events(text, visitor)

    def _events(self, text: str, visitor: str):
        """{"partial"} as the answer grows, then {"done"} or {"error"}."""
        if not self._slots.acquire(blocking=False):
            self.limits.give_back(visitor)
            yield {"error": "Many people are asking at the moment. Wait a few seconds and try again."}
            return
        try:
            answer = {}
            for answer in explain_sentence(text, [w["text"] for w in split(text)], self._send):
                yield {"partial": answer}
            done = {"text": text, "model": "gemma-4", "result": answer}
            if text == EXAMPLE:
                self._example = done
            yield {"done": done | {"left": self.limits.left(visitor)}}
        except ApiError as e:
            self.limits.give_back(visitor)
            if e.code in ("authentication", "refused", "quota_exceeded"):  # the owner may need to act
                print(f"Cloudflare: {e.code} {re.sub(r'[^ -~]', '?', str(e))[:200]}", file=sys.stderr)
            yield {"error": explain(e)}
        finally:
            self._slots.release()


def read_access() -> tuple[str, str]:
    """The Cloudflare account and token: from the host's settings, or typed in on this computer."""
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not (account and token) and sys.stdin.isatty():
        print("From Cloudflare's Workers AI page, under “Use REST API”:")
        account = input("  Account ID: ").strip()
        token = getpass.getpass("  API token (stays hidden, is not saved): ").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{32}", account):
        sys.exit("The Cloudflare Account ID is missing or wrong. It is 32 letters and numbers.")
    if not re.fullmatch(r"[\x21-\x7e]{20,}", token):
        sys.exit("The Cloudflare API token is missing or wrong.")
    return account, token


def main() -> None:
    hosted = "RENDER" in os.environ  # Render sets this
    port = int(os.environ.get("PORT", PORT))
    app = PublicApp(ask_gemma(*read_access()))
    try:
        # Render's visitors come through Cloudflare, which writes this header itself. Unlike
        # X-Forwarded-For, a visitor can't fill it in.
        server = make_server(app, port, "0.0.0.0", "CF-Connecting-IP") if hosted else make_server(app, port)
    except OSError:
        sys.exit(f"Port {port} is in use. The public version may already be running.")
    print("The public version is running" + (f" on port {port}" if hosted else
          f" at http://127.0.0.1:{port}/ for this computer only  (Ctrl+C to stop)"), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
