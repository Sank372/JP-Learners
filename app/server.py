"""The local web server: python -m app.server [--no-open]"""
import json
import queue
import re
import sys
import threading
import webbrowser
from collections import defaultdict
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from app.kanji import lookup
from app.store import Store
from app.translate import MAX_CHARS, MODELS, QUICK, ApiError, ask_gemini, explain, translate
from app.words import split

ROOT = Path(__file__).resolve().parent.parent
PORT = 8420
MAX_BODY = 64_000
# Only these files are ever served.
FILES = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/local.js": ("local.js", "text/javascript"),
}


class BadRequest(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def read_text(body: dict, limit: int = MAX_CHARS) -> str:
    text = body.get("text")
    if not isinstance(text, str) or not text.strip():
        raise BadRequest("Type a sentence first.")
    text = text.strip()
    if len(text) > limit:
        raise BadRequest(f"That's {len(text)} characters. The limit is {limit}, "
                         "so try one or two sentences at a time.")
    return text


class App:
    """One person's own copy, on their own computer."""
    public = False

    def __init__(self, store: Store, send=ask_gemini):
        self.store = store
        self._send = send
        self._locks = defaultdict(threading.Lock)

    def translate(self, body: dict):
        """Check the request, then return the events to stream to the page."""
        text, model = read_text(body), body.get("model")
        if model not in MODELS:
            raise BadRequest("Unknown model.")
        return self._events(text, model)

    def _events(self, text: str, model: str):
        """What the page is told, in order: {"partial"} and {"quick"} from the quick model,
        then {"done"}, or {"kept": why} if only the quick answer came, or {"error"}."""
        # One at a time per sentence, so a double click is sent once.
        with self._locks[text]:
            if saved := self.store.find(text, model):
                yield {"done": saved | {"new": False}}
                return
            words = [w["text"] for w in split(text)]
            told = queue.SimpleQueue()

            def ask(name: str):
                try:
                    answer = {}
                    for answer in translate(text, words, name, self._send):
                        told.put((name, "partial", answer))
                    self.store.add_request(name)
                    told.put((name, "answer", answer))
                except ApiError as e:
                    told.put((name, "error", explain(e)))
                except Exception as e:
                    print(f"{type(e).__name__} while asking {name}", file=sys.stderr)
                    told.put((name, "error", "Something went wrong inside the app."))

            quick = self.store.find(text, QUICK)  # from a time when the careful model was busy
            if quick:
                yield {"quick": quick}
            asked = {model} if quick else {model, QUICK}
            for name in asked:
                threading.Thread(target=ask, args=(name,), daemon=True).start()
            waiting, problem = set(asked), ""
            while waiting:
                name, kind, data = told.get()
                if kind == "partial":
                    if name == QUICK:
                        yield {"partial": data}
                    continue
                waiting.discard(name)
                if kind == "error":
                    if name == model:
                        problem = data
                elif name == model:
                    yield {"done": self.store.save(text, model, data) | {"new": True}}
                    return
                else:
                    quick = self.store.save(text, QUICK, data)
                    yield {"quick": quick}
            yield {"kept": problem} if quick else {"error": problem}

    def add_card(self, body: dict) -> dict:
        fields = [body.get(k) for k in ("kind", "front", "reading", "meaning", "sentence")]
        if not all(isinstance(f, str) for f in fields) or fields[0] not in ("word", "kanji") or not fields[1]:
            raise BadRequest("That card is missing something.")
        self.store.add_card(*fields)
        return {}

    def answer_card(self, id: int, body: dict) -> dict:
        if body.get("answer") not in ("again", "good", "easy"):
            raise BadRequest("Unknown answer.")
        self.store.answer(id, body["answer"])
        return {}

    def route(self, method: str, path: str, body: dict, visitor: str = ""):
        store = self.store
        id = int(m[1]) if (m := re.search(r"/(\d{1,15})(?:/answer)?$", path)) else None
        shape = re.sub(r"/\d{1,15}(?=/answer$|$)", "/#", path)
        match method, shape:
            case "POST", "/api/translate":
                return self.translate(body)
            case "POST", "/api/words":
                return split(read_text(body))
            case "GET", "/api/history":
                return store.history()
            case "GET", "/api/history/#":
                if entry := store.get(id):
                    return entry
            case "DELETE", "/api/history/#":
                store.delete(id)
                return {}
            case "GET", "/api/cards":
                return store.cards()
            case "POST", "/api/cards":
                return self.add_card(body)
            case "DELETE", "/api/cards/#":
                store.delete_card(id)
                return {}
            case "POST", "/api/cards/#/answer":
                return self.answer_card(id, body)
            case "GET", "/api/due":
                return store.due()
            case "GET", "/api/today":
                return {"requests": store.requests_today()}
        if method == "GET" and path.startswith("/api/kanji/"):
            if kanji := lookup(unquote(path.removeprefix("/api/kanji/"))):
                return kanji
        raise BadRequest("Not found.", 404)


class Server(ThreadingHTTPServer):
    request_queue_size = 64  # the usual 5 would turn people away when many arrive together

    def handle_error(self, request, client_address):
        """Say what went wrong without printing who was visiting."""
        print(f"{sys.exc_info()[0].__name__} while answering", file=sys.stderr)


def make_server(app, port: int = PORT, address: str = "127.0.0.1", visitor_header: str = "") -> ThreadingHTTPServer:
    """`app` is an App or a PublicApp. `visitor_header` is where a proxy in front puts the visitor's address."""
    class Handler(BaseHTTPRequestHandler):
        timeout = 30 if app.public else None  # let go of a visitor who says nothing

        def handle_any(self):
            path = self.path.split("?")[0]
            try:
                self._check_sender()
                if self.command in ("GET", "HEAD") and path in FILES:
                    name, kind = FILES[path]
                    page = (ROOT / "web" / name).read_bytes()
                    if app.public and path == "/":
                        page = page.replace(b'<html lang="en">', b'<html lang="en" data-public>')
                    return self._send(200, page, kind)
                status, data = 200, app.route(self.command, path, self._body(), self._visitor())
            except BadRequest as e:
                status, data = e.status, {"error": str(e)}
            except Exception as e:  # keep the server up and tell the user something true
                print(f"{type(e).__name__} on {self.command} {path}", file=sys.stderr)
                status, data = 500, {"error": "Something went wrong inside the app."}
            if isinstance(data, Iterator):
                return self._stream(data)
            self._send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json")

        do_GET = do_HEAD = do_POST = do_DELETE = handle_any

        def _visitor(self) -> str:
            return self.headers.get(visitor_header, "") if visitor_header else self.client_address[0]

        def _check_sender(self):
            """Refuse other websites, so none can use up the free limit."""
            origin = self.headers.get("Origin")
            if app.public:  # reachable at any name, but only its own page may ask
                if origin is not None and origin.partition("://")[2] != self.headers.get("Host"):
                    raise BadRequest("Requests from other sites aren't allowed.", 403)
                return
            hosts = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")}
            if self.headers.get("Host") not in hosts or (
                    origin is not None and origin not in {f"http://{h}" for h in hosts}):
                raise BadRequest("Requests from other sites aren't allowed.", 403)

        def _body(self) -> dict:
            if self.command != "POST":
                return {}
            try:
                length = int(self.headers.get("Content-Length", ""))
                if not 0 <= length <= MAX_BODY:
                    raise BadRequest("That's too much text.", 413)
                body = json.loads(self.rfile.read(length))
            except ValueError:
                raise BadRequest("The request couldn't be read.") from None
            if not isinstance(body, dict):
                raise BadRequest("The request couldn't be read.")
            return body

        def _stream(self, events):
            """Send one JSON object per line. If the page goes away, the owner's answer is still
            finished and saved. A visitor's is stopped, because nobody would see it."""
            self._start("application/x-ndjson")
            listening = True
            try:
                for event in events:
                    if listening:
                        try:
                            self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
                            self.wfile.flush()
                        except OSError:
                            listening = False
                            if app.public:
                                events.close()
                                return
            except Exception as e:
                print(f"{type(e).__name__} while streaming", file=sys.stderr)
                if listening:
                    self.wfile.write(b'{"error": "Something went wrong inside the app."}\n')

        def _send(self, status: int, data: bytes, kind: str):
            self._start(kind, status, len(data))
            if self.command != "HEAD":
                self.wfile.write(data)

        def _start(self, kind: str, status: int = 200, length: int | None = None):
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            if length is not None:
                self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
            self.end_headers()

        def log_message(self, *args):
            pass  # don't print the owner's sentences to the terminal

    return Server((address, port), Handler)


def main() -> None:
    url = f"http://127.0.0.1:{PORT}/"
    try:
        server = make_server(App(Store(ROOT / "data" / "learner.db")))
    except OSError:
        sys.exit(f"Port {PORT} is in use. The translator may already be running: {url}")
    print(f"Translator running at {url}  (Ctrl+C to stop)")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
